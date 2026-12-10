from datetime import datetime, timezone, timedelta
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import Response
from pydantic import BaseModel, Field
from sqlalchemy import desc
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.db_models import ScanRecord, ThreatAlert, ThreatReport, User
from app.services.auth_service import get_optional_user
from app.services.pdf_service import generate_scan_pdf_bytes

router = APIRouter(prefix="/api", tags=["Dashboard, History, Alerts & Threat Map"])


@router.get("/dashboard/stats")
def get_dashboard_stats(
    db: Session = Depends(get_db),
    current_user: Optional[User] = Depends(get_optional_user),
):
    scans_q = db.query(ScanRecord)
    alerts_q = db.query(ThreatAlert)
    # Show user's scans + public/demo scans if logged in or all if guest
    if current_user:
        scans = scans_q.filter((ScanRecord.user_id == current_user.id) | (ScanRecord.user_id.is_(None))).order_by(desc(ScanRecord.created_at)).all()
        alerts = alerts_q.filter((ThreatAlert.user_id == current_user.id) | (ThreatAlert.user_id.is_(None))).order_by(desc(ThreatAlert.created_at)).all()
    else:
        scans = scans_q.order_by(desc(ScanRecord.created_at)).all()
        alerts = alerts_q.order_by(desc(ThreatAlert.created_at)).all()

    total_scans = len(scans)
    suspicious_detected = sum(1 for s in scans if s.risk_level in ("MEDIUM", "HIGH", "CRITICAL"))
    high_risk_alerts = sum(1 for s in scans if s.risk_level in ("HIGH", "CRITICAL"))
    unread_alerts = sum(1 for a in alerts if not a.is_read)

    # Category distribution
    cat_counts: dict[str, int] = {}
    sev_counts = {"LOW": 0, "MEDIUM": 0, "HIGH": 0, "CRITICAL": 0}
    module_counts: dict[str, int] = {}

    for s in scans:
        cat = s.threat_category or "Other"
        cat_counts[cat] = cat_counts.get(cat, 0) + 1
        sev = (s.risk_level or "LOW").upper()
        if sev in sev_counts:
            sev_counts[sev] += 1
        mod = s.primary_module or "multimodal"
        module_counts[mod] = module_counts.get(mod, 0) + 1

    # Last 7 days trend
    now = datetime.now(timezone.utc)
    daily_map: dict[str, dict] = {}
    for d in range(6, -1, -1):
        day_str = (now - timedelta(days=d)).strftime("%b %d")
        daily_map[day_str] = {"date": day_str, "total": 0, "flagged": 0}

    for s in scans:
        if s.created_at:
            dt = s.created_at if s.created_at.tzinfo else s.created_at.replace(tzinfo=timezone.utc)
            day_str = dt.strftime("%b %d")
            if day_str in daily_map:
                daily_map[day_str]["total"] += 1
                if s.risk_level in ("MEDIUM", "HIGH", "CRITICAL"):
                    daily_map[day_str]["flagged"] += 1

    avg_risk = round(sum(s.risk_score for s in scans) / total_scans, 1) if total_scans else 0.0

    return {
        "total_scans": total_scans,
        "suspicious_detected": suspicious_detected,
        "high_risk_alerts": high_risk_alerts,
        "unread_alerts": unread_alerts,
        "average_risk_score": avg_risk,
        "category_distribution": [
            {"name": k[:28], "value": v}
            for k, v in sorted(cat_counts.items(), key=lambda x: x[1], reverse=True)[:7]
        ],
        "severity_distribution": [
            {"severity": k, "count": v} for k, v in sev_counts.items()
        ],
        "module_usage": [
            {"module": k, "count": v} for k, v in module_counts.items()
        ],
        "detection_trends": list(daily_map.values()),
        "recent_scans": [
            {
                "id": s.id,
                "primary_module": s.primary_module,
                "input_types": s.input_types,
                "threat_category": s.threat_category,
                "risk_level": s.risk_level,
                "risk_score": s.risk_score,
                "summary": s.summary,
                "created_at": s.created_at.isoformat() if s.created_at else None,
            }
            for s in scans[:6]
        ],
        "recent_alerts": [
            {
                "id": a.id,
                "scan_id": a.scan_id,
                "threat_type": a.threat_type,
                "severity": a.severity,
                "risk_score": a.risk_score,
                "title": a.title,
                "explanation": a.explanation,
                "recommended_action": a.recommended_action,
                "is_read": a.is_read,
                "created_at": a.created_at.isoformat() if a.created_at else None,
            }
            for a in alerts[:8]
        ],
    }


@router.get("/scans")
def list_scans(
    q: Optional[str] = Query(default=None),
    risk_level: Optional[str] = Query(default=None),
    module: Optional[str] = Query(default=None),
    sort: str = Query(default="newest"),
    db: Session = Depends(get_db),
    current_user: Optional[User] = Depends(get_optional_user),
):
    query = db.query(ScanRecord)
    if current_user:
        query = query.filter((ScanRecord.user_id == current_user.id) | (ScanRecord.user_id.is_(None)))

    if risk_level and risk_level != "ALL":
        query = query.filter(ScanRecord.risk_level == risk_level.upper())
    if module and module != "ALL":
        query = query.filter(ScanRecord.primary_module == module)

    if sort == "oldest":
        query = query.order_by(ScanRecord.created_at.asc())
    elif sort == "highest_risk":
        query = query.order_by(ScanRecord.risk_score.desc())
    else:
        query = query.order_by(ScanRecord.created_at.desc())

    rows = query.limit(200).all()
    if q and q.strip():
        needle = q.strip().lower()
        rows = [
            r for r in rows
            if needle in r.id.lower()
            or needle in (r.threat_category or "").lower()
            or needle in (r.summary or "").lower()
            or needle in (r.input_preview or "").lower()
        ]

    return {
        "total": len(rows),
        "scans": [
            {
                "id": r.id,
                "primary_module": r.primary_module,
                "input_types": r.input_types,
                "language": r.language,
                "threat_category": r.threat_category,
                "risk_level": r.risk_level,
                "risk_score": r.risk_score,
                "detection_confidence": r.detection_confidence,
                "summary": r.summary,
                "input_preview": r.input_preview,
                "created_at": r.created_at.isoformat() if r.created_at else None,
            }
            for r in rows
        ],
    }


@router.get("/scans/{scan_id}")
def get_scan_detail(scan_id: str, db: Session = Depends(get_db)):
    rec = db.query(ScanRecord).filter(ScanRecord.id == scan_id).first()
    if not rec:
        raise HTTPException(status_code=404, detail="Scan record not found.")
    return {
        "id": rec.id,
        "primary_module": rec.primary_module,
        "input_types": rec.input_types,
        "language": rec.language,
        "threat_category": rec.threat_category,
        "risk_level": rec.risk_level,
        "risk_score": rec.risk_score,
        "detection_confidence": rec.detection_confidence,
        "summary": rec.summary,
        "input_preview": rec.input_preview,
        "created_at": rec.created_at.isoformat() if rec.created_at else None,
        "result": rec.result_json,
    }


@router.get("/scans/{scan_id}/pdf")
def download_scan_pdf(scan_id: str, lang: Optional[str] = Query(default=None), db: Session = Depends(get_db)):
    rec = db.query(ScanRecord).filter(ScanRecord.id == scan_id).first()
    if not rec:
        raise HTTPException(status_code=404, detail="Scan record not found.")
    pdf_bytes = generate_scan_pdf_bytes({
        "id": rec.id,
        "primary_module": rec.primary_module,
        "input_types": rec.input_types,
        "language": rec.language,
        "threat_category": rec.threat_category,
        "risk_level": rec.risk_level,
        "risk_score": rec.risk_score,
        "detection_confidence": rec.detection_confidence,
        "summary": rec.summary,
        "created_at": rec.created_at.isoformat() if rec.created_at else "",
        "result_json": rec.result_json,
    }, lang=lang)
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="TRUSTGUARD_Report_{rec.id}.pdf"'},
    )


@router.delete("/scans/{scan_id}")
def delete_scan(scan_id: str, db: Session = Depends(get_db)):
    rec = db.query(ScanRecord).filter(ScanRecord.id == scan_id).first()
    if not rec:
        raise HTTPException(status_code=404, detail="Scan record not found.")
    db.query(ThreatAlert).filter(ThreatAlert.scan_id == scan_id).delete()
    db.delete(rec)
    db.commit()
    return {"deleted": True, "id": scan_id}


@router.get("/alerts")
def list_alerts(db: Session = Depends(get_db)):
    alerts = db.query(ThreatAlert).order_by(desc(ThreatAlert.created_at)).limit(50).all()
    return {
        "unread_count": sum(1 for a in alerts if not a.is_read),
        "alerts": [
            {
                "id": a.id,
                "scan_id": a.scan_id,
                "threat_type": a.threat_type,
                "severity": a.severity,
                "risk_score": a.risk_score,
                "title": a.title,
                "explanation": a.explanation,
                "recommended_action": a.recommended_action,
                "is_read": a.is_read,
                "created_at": a.created_at.isoformat() if a.created_at else None,
            }
            for a in alerts
        ],
    }


@router.post("/alerts/{alert_id}/read")
def mark_alert_read(alert_id: str, db: Session = Depends(get_db)):
    alert = db.query(ThreatAlert).filter(ThreatAlert.id == alert_id).first()
    if not alert:
        raise HTTPException(status_code=404, detail="Alert not found.")
    alert.is_read = True
    db.commit()
    return {"ok": True}


@router.post("/alerts/read-all")
def mark_all_alerts_read(db: Session = Depends(get_db)):
    db.query(ThreatAlert).update({ThreatAlert.is_read: True})
    db.commit()
    return {"ok": True}


INDIAN_STATES = {
    "Andhra Pradesh": (15.9129, 79.7400, "Vijayawada"),
    "Arunachal Pradesh": (28.2180, 94.7278, "Itanagar"),
    "Assam": (26.2006, 92.9376, "Guwahati"),
    "Bihar": (25.0961, 85.3131, "Patna"),
    "Chhattisgarh": (21.2787, 81.8661, "Raipur"),
    "Delhi": (28.6139, 77.2090, "New Delhi"),
    "Goa": (15.2993, 74.1240, "Panaji"),
    "Gujarat": (22.2587, 71.1924, "Ahmedabad"),
    "Haryana": (29.0588, 76.0856, "Gurugram"),
    "Himachal Pradesh": (31.1048, 77.1734, "Shimla"),
    "Jharkhand": (23.6102, 85.2799, "Ranchi"),
    "Karnataka": (15.3173, 75.7139, "Bengaluru"),
    "Kerala": (10.8505, 76.2711, "Kochi"),
    "Madhya Pradesh": (22.9734, 78.6569, "Bhopal"),
    "Maharashtra": (19.7515, 75.7139, "Mumbai"),
    "Odisha": (20.9517, 85.0985, "Bhubaneswar"),
    "Punjab": (31.1471, 75.3412, "Chandigarh"),
    "Rajasthan": (27.0238, 74.2179, "Jaipur"),
    "Tamil Nadu": (11.1271, 78.6569, "Chennai"),
    "Telangana": (18.1124, 79.0193, "Hyderabad"),
    "Uttar Pradesh": (26.8467, 80.9462, "Lucknow"),
    "Uttarakhand": (30.0668, 79.0193, "Dehradun"),
    "West Bengal": (22.9868, 87.8550, "Kolkata"),
}

CITY_COORDINATES = {
    "Hyderabad": (17.3850, 78.4867, "Telangana"),
    "Bengaluru": (12.9716, 77.5946, "Karnataka"),
    "Mumbai": (19.0760, 72.8777, "Maharashtra"),
    "New Delhi": (28.6139, 77.2090, "Delhi"),
    "Chennai": (13.0827, 80.2707, "Tamil Nadu"),
    "Kolkata": (22.5726, 88.3639, "West Bengal"),
    "Ahmedabad": (23.0225, 72.5714, "Gujarat"),
    "Pune": (18.5204, 73.8567, "Maharashtra"),
    "Lucknow": (26.8467, 80.9462, "Uttar Pradesh"),
    "Visakhapatnam": (17.6868, 83.2185, "Andhra Pradesh"),
    "Vijayawada": (16.5062, 80.6480, "Andhra Pradesh"),
    "Jaipur": (26.9124, 75.7873, "Rajasthan"),
    "Kochi": (9.9312, 76.2673, "Kerala"),
}


class ThreatReportCreate(BaseModel):
    title: Optional[str] = Field(default=None, max_length=120)
    category: str
    state: str
    district: Optional[str] = Field(default="", max_length=80)
    city: Optional[str] = None
    description: str = Field(min_length=8, max_length=600)
    incident_date: Optional[str] = None
    supporting_evidence: Optional[str] = Field(default="", max_length=300)


@router.get("/threat-map")
def get_threat_map(
    category: Optional[str] = Query(default=None),
    source_type: Optional[str] = Query(default=None),
    state: Optional[str] = Query(default=None),
    days: Optional[int] = Query(default=None),
    db: Session = Depends(get_db),
):
    q = db.query(ThreatReport).filter(ThreatReport.verification_status != "rejected").order_by(desc(ThreatReport.reported_at))
    if category and category != "ALL":
        q = q.filter(ThreatReport.category == category)
    if source_type and source_type != "ALL":
        q = q.filter(ThreatReport.source_type == source_type)
    if state and state != "ALL":
        q = q.filter(ThreatReport.state_or_region == state)

    reports = q.all()
    if days and days > 0:
        cutoff = datetime.now(timezone.utc) - timedelta(days=days)
        filtered = []
        for r in reports:
            dt = r.reported_at if r.reported_at.tzinfo else r.reported_at.replace(tzinfo=timezone.utc)
            if dt >= cutoff:
                filtered.append(r)
        reports = filtered

    state_agg: dict[str, dict] = {}
    by_category: dict[str, int] = {}
    for r in reports:
        st = r.state_or_region
        cat = r.category
        by_category[cat] = by_category.get(cat, 0) + 1
        d_str = r.incident_date or (r.reported_at.strftime("%Y-%m-%d") if r.reported_at else "")
        if st not in state_agg:
            state_agg[st] = {
                "region": st,
                "count": 0,
                "categories": {},
                "earliest_date": d_str,
                "latest_date": d_str,
            }
        agg = state_agg[st]
        agg["count"] += 1
        agg["categories"][cat] = agg["categories"].get(cat, 0) + 1
        if d_str:
            if not agg["earliest_date"] or d_str < agg["earliest_date"]:
                agg["earliest_date"] = d_str
            if not agg["latest_date"] or d_str > agg["latest_date"]:
                agg["latest_date"] = d_str

    region_stats = []
    for st, agg in state_agg.items():
        top_cat = max(agg["categories"].items(), key=lambda x: x[1])[0] if agg["categories"] else "phishing"
        region_stats.append({
            "region": st,
            "count": agg["count"],
            "most_common_category": top_cat,
            "earliest_date": agg["earliest_date"],
            "latest_date": agg["latest_date"],
        })
    region_stats.sort(key=lambda x: x["count"], reverse=True)

    return {
        "available_states": sorted(INDIAN_STATES.keys()),
        "available_cities": list(CITY_COORDINATES.keys()),
        "total_reports": len(reports),
        "verified_reference_count": sum(1 for r in reports if r.source_type == "verified_reference"),
        "user_reported_count": sum(1 for r in reports if r.source_type == "user_reported"),
        "verified_incident_count": sum(1 for r in reports if r.verification_status == "verified"),
        "region_stats": region_stats,
        "category_stats": [{"category": k, "count": v} for k, v in sorted(by_category.items(), key=lambda x: x[1], reverse=True)],
        "reports": [
            {
                "id": r.id,
                "title": r.title,
                "category": r.category,
                "state_or_region": r.state_or_region,
                "city": r.city,
                "district": r.district or "",
                "latitude": r.latitude,
                "longitude": r.longitude,
                "description": r.description,
                "incident_date": r.incident_date or (r.reported_at.strftime("%Y-%m-%d") if r.reported_at else ""),
                "supporting_evidence": r.supporting_evidence or "",
                "source_type": r.source_type,
                "verification_status": r.verification_status or ("reference_advisory" if r.source_type == "verified_reference" else "unverified"),
                "reported_at": r.reported_at.isoformat() if r.reported_at else None,
            }
            for r in reports
        ],
    }


@router.post("/threat-map/report")
def submit_threat_report(
    payload: ThreatReportCreate,
    db: Session = Depends(get_db),
    current_user: Optional[User] = Depends(get_optional_user),
):
    state_name = payload.state.strip()
    if state_name in INDIAN_STATES:
        lat, lon, default_city = INDIAN_STATES[state_name]
    elif payload.city and payload.city in CITY_COORDINATES:
        lat, lon, state_name = CITY_COORDINATES[payload.city]
        default_city = payload.city
    else:
        raise HTTPException(status_code=400, detail="Please select a valid Indian state.")

    city_val = (payload.city or payload.district or default_city).strip()
    title_val = (payload.title or "").strip() or f"{payload.category.replace('_', ' ').title()} report in {state_name}"
    inc_date = (payload.incident_date or datetime.now(timezone.utc).strftime("%Y-%m-%d")).strip()

    rep = ThreatReport(
        user_id=current_user.id if current_user else None,
        title=title_val[:120],
        category=payload.category,
        state_or_region=state_name,
        city=city_val,
        district=(payload.district or "").strip(),
        latitude=lat,
        longitude=lon,
        description=payload.description.strip(),
        incident_date=inc_date,
        supporting_evidence=(payload.supporting_evidence or "").strip(),
        source_type="user_reported",
        verification_status="unverified",
    )
    db.add(rep)
    db.commit()
    db.refresh(rep)
    return {
        "id": rep.id,
        "title": rep.title,
        "category": rep.category,
        "state_or_region": rep.state_or_region,
        "city": rep.city,
        "district": rep.district or "",
        "latitude": rep.latitude,
        "longitude": rep.longitude,
        "description": rep.description,
        "incident_date": rep.incident_date,
        "supporting_evidence": rep.supporting_evidence or "",
        "source_type": rep.source_type,
        "verification_status": rep.verification_status,
        "reported_at": rep.reported_at.isoformat() if rep.reported_at else None,
    }
