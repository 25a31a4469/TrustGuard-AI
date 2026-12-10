"""
Community Threat Intelligence Router for TRUSTGUARD AI.

Features:
- Privacy redaction on public descriptions/evidence (automatically masks 10-digit phone numbers,
  long bank account digits, and local email usernames before storing public community reports).
- Duplicate report detection via normalized fingerprint + overlapping description check.
- Separates Community Reports (`user_reported`) from Reference Advisories (`verified_reference`).
- Admin moderation workflow (`unverified` -> `under_review` -> `verified` | `rejected`).
- Automatically feeds India Threat Map regional aggregates.
"""

from datetime import datetime, timezone
import hashlib
import re
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, Query, status
from pydantic import BaseModel, Field
from sqlalchemy import desc
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.db_models import ThreatReport, User
from app.routers.data_router import INDIAN_STATES
from app.services.auth_service import get_admin_user, get_current_user, get_optional_user


router = APIRouter(prefix="/api/community", tags=["Community Threat Intelligence"])


COMMUNITY_CATEGORIES = {
    "fake_job",
    "suspicious_phone",
    "phishing_url",
    "upi_scam",
    "fake_govt_scheme",
    "voice_impersonation",
    "fraudulent_social_account",
    "job_scam",
    "phishing",
    "bank_impersonation",
}

ALLOWED_STATUSES = {"unverified", "under_review", "verified", "rejected"}


def _redact_private_details(text: str) -> str:
    """Protect user privacy by masking 10-digit phone numbers, bank accounts, and personal emails."""
    if not text:
        return ""
    # Mask 10+ digit Indian mobile / account numbers (keep last 3 digits for context)
    redacted = re.sub(r"\b(?:\+91[-\s]?)?(\d{6,13})(\d{3})\b", r"[REDACTED-\2]", text)
    # Mask personal email user parts while keeping domain visible
    redacted = re.sub(r"\b([A-Za-z0-9._%+-]{2})[A-Za-z0-9._%+-]*@([A-Za-z0-9.-]+\.[A-Za-z]{2,})\b", r"\1***@\2", redacted)
    return redacted.strip()


def _compute_fingerprint(category: str, state: str, url: str, description: str) -> str:
    norm_desc = re.sub(r"\s+", " ", description.lower()).strip()[:160]
    norm_url = url.lower().strip()
    raw = f"{category.lower()}|{state.lower()}|{norm_url}|{norm_desc}"
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()[:24]


class CommunityReportRequest(BaseModel):
    category: str = Field(min_length=2, max_length=60)
    state_or_region: str = Field(min_length=2, max_length=80)
    district: Optional[str] = Field(default="", max_length=80)
    description: str = Field(min_length=12, max_length=1500)
    incident_date: Optional[str] = Field(default=None, max_length=32)
    supporting_evidence: Optional[str] = Field(default="", max_length=600)
    reported_url: Optional[str] = Field(default="", max_length=400)


class ModerationUpdateRequest(BaseModel):
    verification_status: str
    moderator_note: Optional[str] = Field(default="", max_length=300)


@router.get("/reports")
def list_community_reports(
    category: Optional[str] = Query(default="ALL"),
    status_filter: Optional[str] = Query(default="ALL"),
    state: Optional[str] = Query(default="ALL"),
    q: Optional[str] = Query(default=None),
    db: Session = Depends(get_db),
):
    rows = db.query(ThreatReport).order_by(desc(ThreatReport.reported_at)).all()

    community_rows = [r for r in rows if r.source_type != "verified_reference"]
    reference_rows = [r for r in rows if r.source_type == "verified_reference"]

    def _matches(r: ThreatReport) -> bool:
        if category and category != "ALL" and r.category.lower() != category.lower():
            return False
        if status_filter and status_filter != "ALL" and (r.verification_status or "unverified").lower() != status_filter.lower():
            return False
        if state and state != "ALL" and r.state_or_region.lower() != state.lower():
            return False
        if q and q.strip():
            needle = q.strip().lower()
            blob = f"{r.title} {r.description} {r.state_or_region} {r.district or ''} {r.reported_url or ''}".lower()
            if needle not in blob:
                return False
        return True

    filtered_community = [r for r in community_rows if _matches(r)]

    status_counts = {
        "unverified": sum(1 for r in community_rows if r.verification_status == "unverified"),
        "under_review": sum(1 for r in community_rows if r.verification_status == "under_review"),
        "verified": sum(1 for r in community_rows if r.verification_status == "verified"),
        "rejected": sum(1 for r in community_rows if r.verification_status == "rejected"),
    }

    return {
        "total_community": len(filtered_community),
        "total_reference_advisories": len(reference_rows),
        "status_summary": status_counts,
        "privacy_notice": "Personal phone numbers, bank digits, and user emails are automatically masked before public display.",
        "community_reports": [
            {
                "id": r.id,
                "title": r.title,
                "category": r.category,
                "state_or_region": r.state_or_region,
                "district": r.district or "",
                "description": r.description,
                "incident_date": r.incident_date or (r.reported_at.strftime("%Y-%m-%d") if r.reported_at else ""),
                "supporting_evidence": r.supporting_evidence or "",
                "reported_url": r.reported_url or "",
                "source_type": r.source_type,
                "verification_status": r.verification_status,
                "moderator_note": r.moderator_note or "",
                "reported_at": r.reported_at.isoformat() if r.reported_at else None,
            }
            for r in filtered_community
        ],
        "verified_advisories": [
            {
                "id": r.id,
                "title": r.title,
                "category": r.category,
                "state_or_region": r.state_or_region,
                "description": r.description,
                "incident_date": r.incident_date or "",
                "verification_status": r.verification_status,
            }
            for r in reference_rows
        ],
    }


@router.post("/reports", status_code=status.HTTP_201_CREATED)
def submit_community_report(
    payload: CommunityReportRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    safe_desc = _redact_private_details(payload.description)
    safe_evidence = _redact_private_details(payload.supporting_evidence or "")
    safe_url = (payload.reported_url or "").strip()[:400]
    cat_norm = payload.category.strip().lower()
    state_norm = payload.state_or_region.strip()
    fp = _compute_fingerprint(cat_norm, state_norm, safe_url, safe_desc)

    # Duplicate report check
    existing_dup = db.query(ThreatReport).filter(
        ThreatReport.report_fingerprint == fp,
        ThreatReport.verification_status != "rejected",
    ).first()
    if existing_dup:
        return {
            "duplicate_detected": True,
            "message": f"Similar report already exists ({existing_dup.id}, status: {existing_dup.verification_status}). Duplicate entry prevented to maintain accurate Threat Map statistics.",
            "existing_report_id": existing_dup.id,
            "verification_status": existing_dup.verification_status,
        }

    coords = INDIAN_STATES.get(state_norm)
    lat, lon = (coords[0], coords[1]) if coords else (22.9734, 78.6569)
    report = ThreatReport(
        user_id=current_user.id,
        title=f"Community Report: {cat_norm.replace('_', ' ').title()}",
        category=cat_norm,
        state_or_region=state_norm,
        city=payload.district.strip() if payload.district else state_norm,
        district=(payload.district or "").strip(),
        latitude=lat,
        longitude=lon,
        description=safe_desc,
        incident_date=payload.incident_date or datetime.now(timezone.utc).strftime("%Y-%m-%d"),
        supporting_evidence=safe_evidence,
        reported_url=safe_url,
        report_fingerprint=fp,
        source_type="user_reported",
        verification_status="unverified",
    )
    db.add(report)
    db.commit()
    db.refresh(report)

    return {
        "duplicate_detected": False,
        "message": "Report submitted cleanly with privacy redaction. Marked UNVERIFIED pending moderator review.",
        "report": {
            "id": report.id,
            "category": report.category,
            "state_or_region": report.state_or_region,
            "district": report.district,
            "description": report.description,
            "verification_status": report.verification_status,
            "reported_at": report.reported_at.isoformat() if report.reported_at else None,
        },
    }


@router.patch("/reports/{report_id}/status")
def moderate_community_report(
    report_id: str,
    payload: ModerationUpdateRequest,
    admin_user: User = Depends(get_admin_user),
    db: Session = Depends(get_db),
):
    new_status = payload.verification_status.lower().strip()
    if new_status not in ALLOWED_STATUSES:
        raise HTTPException(status_code=400, detail=f"Invalid verification status. Allowed: {sorted(ALLOWED_STATUSES)}")

    report = db.query(ThreatReport).filter(ThreatReport.id == report_id).first()
    if not report:
        raise HTTPException(status_code=404, detail="Community report not found.")
    if report.source_type == "verified_reference":
        raise HTTPException(status_code=400, detail="Built-in reference advisories cannot be altered here.")

    report.verification_status = new_status
    report.source_type = "verified_incident" if new_status == "verified" else "user_reported"
    if payload.moderator_note:
        report.moderator_note = payload.moderator_note.strip()[:300]
    db.commit()
    db.refresh(report)

    return {
        "id": report.id,
        "verification_status": report.verification_status,
        "source_type": report.source_type,
        "moderator_note": report.moderator_note,
    }
