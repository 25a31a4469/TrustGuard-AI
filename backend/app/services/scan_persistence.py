"""
Persistence helpers for saving ScanRecords, generating ThreatAlerts,
migrating ThreatReport columns, and seeding documented regional cyber-awareness
reference patterns for India Threat Map.
"""

from typing import Any, Dict, List, Optional
from datetime import datetime, timezone, timedelta
from sqlalchemy import text
from sqlalchemy.engine import Engine
from sqlalchemy.orm import Session

from app.models.db_models import ScanRecord, ThreatAlert, ThreatReport, User


def ensure_threat_report_columns(engine: Engine) -> None:
    """Safely add new User / ThreatReport columns if an existing SQLite DB lacks them."""
    if not str(engine.url).startswith("sqlite"):
        return
    with engine.connect() as conn:
        user_cols = {row[1] for row in conn.execute(text("PRAGMA table_info(users)")).fetchall()}
        if "phone_number" not in user_cols:
            conn.execute(text("ALTER TABLE users ADD COLUMN phone_number VARCHAR DEFAULT ''"))
        if "role" not in user_cols:
            conn.execute(text("ALTER TABLE users ADD COLUMN role VARCHAR DEFAULT 'user'"))

        cols = {row[1] for row in conn.execute(text("PRAGMA table_info(threat_reports)")).fetchall()}
        migrations = {
            "district": "ALTER TABLE threat_reports ADD COLUMN district VARCHAR DEFAULT ''",
            "incident_date": "ALTER TABLE threat_reports ADD COLUMN incident_date VARCHAR",
            "supporting_evidence": "ALTER TABLE threat_reports ADD COLUMN supporting_evidence TEXT DEFAULT ''",
            "reported_url": "ALTER TABLE threat_reports ADD COLUMN reported_url VARCHAR DEFAULT ''",
            "report_fingerprint": "ALTER TABLE threat_reports ADD COLUMN report_fingerprint VARCHAR DEFAULT ''",
            "moderator_note": "ALTER TABLE threat_reports ADD COLUMN moderator_note TEXT DEFAULT ''",
            "verification_status": "ALTER TABLE threat_reports ADD COLUMN verification_status VARCHAR DEFAULT 'reference_advisory'",
        }
        for col_name, ddl in migrations.items():
            if col_name not in cols:
                conn.execute(text(ddl))
        conn.commit()


def save_scan_and_alert(
    db: Session,
    *,
    user: Optional[User],
    primary_module: str,
    input_types: List[str],
    language: str,
    threat_category: str,
    risk_level: str,
    risk_score: float,
    detection_confidence: float,
    summary: str,
    input_preview: str,
    result_json: Dict[str, Any],
) -> ScanRecord:
    record = ScanRecord(
        user_id=user.id if user else None,
        primary_module=primary_module,
        input_types=input_types,
        language=language,
        threat_category=threat_category,
        risk_level=risk_level.upper(),
        risk_score=float(risk_score),
        detection_confidence=float(detection_confidence),
        summary=summary,
        input_preview=(input_preview or "")[:300],
        result_json=result_json,
    )
    db.add(record)
    db.flush()

    if record.risk_level in ("MEDIUM", "HIGH", "CRITICAL"):
        xai = result_json.get("explainable_ai") or {}
        recs = xai.get("recommended_actions") or result_json.get("recommendations") or [
            "Review extracted evidence and avoid sharing OTPs, PINs, or clicking unverified links."
        ]
        alert = ThreatAlert(
            scan_id=record.id,
            user_id=user.id if user else None,
            threat_type=threat_category,
            severity=record.risk_level,
            risk_score=record.risk_score,
            title=f"{record.risk_level}: {threat_category}",
            explanation=summary,
            recommended_action=recs[0] if recs else "Verify independently before taking action.",
        )
        db.add(alert)

    db.commit()
    db.refresh(record)
    return record


REFERENCE_INDIA_PATTERNS = [
    {
        "title": "UPI Collect & QR Payment Fraud Advisories",
        "category": "upi_scam",
        "state_or_region": "Telangana",
        "city": "Hyderabad",
        "district": "Hyderabad",
        "latitude": 17.3850,
        "longitude": 78.4867,
        "description": "Public CyberDost/Cyberabad awareness pattern: fake marketplace buyers sending UPI collect QR codes claiming victims must enter PIN to receive money.",
        "source_type": "verified_reference",
        "verification_status": "reference_advisory",
    },
    {
        "title": "Digital Arrest & Courier Impersonation Pattern",
        "category": "bank_impersonation",
        "state_or_region": "Maharashtra",
        "city": "Mumbai",
        "district": "Mumbai Suburban",
        "latitude": 19.0760,
        "longitude": 72.8777,
        "description": "Documented I4C advisory pattern: scammers posing as bank compliance, Customs, or Cyber Police on video calls coercing victims to transfer funds.",
        "source_type": "verified_reference",
        "verification_status": "reference_advisory",
    },
    {
        "title": "Prepaid Telegram Task & Fake Job Offer Pattern",
        "category": "job_scam",
        "state_or_region": "Karnataka",
        "city": "Bengaluru",
        "district": "Bengaluru Urban",
        "latitude": 12.9716,
        "longitude": 77.5946,
        "description": "Reported regional fraud trend targeting tech professionals and students via YouTube-like prepaid tasks and fake HR onboarding fees.",
        "source_type": "verified_reference",
        "verification_status": "reference_advisory",
    },
    {
        "title": "Bank KYC / PAN Update Phishing SMS Campaigns",
        "category": "phishing",
        "state_or_region": "Delhi",
        "city": "New Delhi",
        "district": "New Delhi",
        "latitude": 28.6139,
        "longitude": 77.2090,
        "description": "Recurring typosquatted banking SMS links impersonating major Indian banks and electricity boards threatening immediate disconnection.",
        "source_type": "verified_reference",
        "verification_status": "reference_advisory",
    },
    {
        "title": "AI Voice Clone Family Emergency Scam Advisory",
        "category": "voice_clone",
        "state_or_region": "Tamil Nadu",
        "city": "Chennai",
        "district": "Chennai",
        "latitude": 13.0827,
        "longitude": 80.2707,
        "description": "Emerging advisory warning families against short cloned-voice calls claiming relatives are in hospital/police custody needing instant UPI transfers.",
        "source_type": "verified_reference",
        "verification_status": "reference_advisory",
    },
    {
        "title": "Fake Government Subsidy & Free Laptop Scheme Portal",
        "category": "fake_govt",
        "state_or_region": "Uttar Pradesh",
        "city": "Lucknow",
        "district": "Lucknow",
        "latitude": 26.8467,
        "longitude": 80.9462,
        "description": "PIB Fact Check documented pattern of viral WhatsApp forwards promising free government laptops or PM scheme payouts via lookalike portals.",
        "source_type": "verified_reference",
        "verification_status": "reference_advisory",
    },
    {
        "title": "Altered UPI Payment Receipt Merchant Fraud",
        "category": "upi_scam",
        "state_or_region": "Gujarat",
        "city": "Ahmedabad",
        "district": "Ahmedabad",
        "latitude": 23.0225,
        "longitude": 72.5714,
        "description": "Merchant awareness advisory involving edited payment confirmation screenshots lacking valid 12-digit UTR settlement.",
        "source_type": "verified_reference",
        "verification_status": "reference_advisory",
    },
    {
        "title": "Bank KYC & SIM-Swap Call Forwarding Phishing",
        "category": "bank_impersonation",
        "state_or_region": "West Bengal",
        "city": "Kolkata",
        "district": "Kolkata",
        "latitude": 22.5726,
        "longitude": 88.3639,
        "description": "Bank & telecom impersonation warnings involving *401# call forwarding codes and fake e-KYC verification links.",
        "source_type": "verified_reference",
        "verification_status": "reference_advisory",
    },
    {
        "title": "Fake State Ration & PM-KISAN Verification APK",
        "category": "fake_govt",
        "state_or_region": "Andhra Pradesh",
        "city": "Vijayawada",
        "district": "NTR",
        "latitude": 16.5062,
        "longitude": 80.6480,
        "description": "Cyber-awareness advisory on malicious APK files circulated on WhatsApp disguised as government welfare KYC updates.",
        "source_type": "verified_reference",
        "verification_status": "reference_advisory",
    },
    {
        "title": "Fake Airport & Overseas Recruitment Fee Scam",
        "category": "job_scam",
        "state_or_region": "Kerala",
        "city": "Kochi",
        "district": "Ernakulam",
        "latitude": 9.9312,
        "longitude": 76.2673,
        "description": "Advisory regarding fraudulent overseas job appointment letters demanding UPI registration deposits.",
        "source_type": "verified_reference",
        "verification_status": "reference_advisory",
    },
]


def seed_reference_threat_reports(db: Session) -> None:
    existing = db.query(ThreatReport).filter(ThreatReport.source_type == "verified_reference").count()
    now = datetime.now(timezone.utc)
    if existing == 0:
        for idx, item in enumerate(REFERENCE_INDIA_PATTERNS):
            dt = now - timedelta(days=idx * 2)
            rep = ThreatReport(
                title=item["title"],
                category=item["category"],
                state_or_region=item["state_or_region"],
                city=item["city"],
                district=item["district"],
                latitude=item["latitude"],
                longitude=item["longitude"],
                description=item["description"],
                incident_date=dt.strftime("%Y-%m-%d"),
                supporting_evidence="Public CyberDost / I4C / PIB Fact Check advisory pattern",
                source_type=item["source_type"],
                verification_status=item["verification_status"],
                reported_at=dt,
            )
            db.add(rep)
        db.commit()
    else:
        # Ensure existing reference records have non-null incident_date/verification_status
        rows = db.query(ThreatReport).filter(ThreatReport.incident_date.is_(None)).all()
        for r in rows:
            dt = r.reported_at or now
            r.incident_date = dt.strftime("%Y-%m-%d")
            if not r.verification_status:
                r.verification_status = "reference_advisory" if r.source_type == "verified_reference" else "unverified"
        if rows:
            db.commit()
