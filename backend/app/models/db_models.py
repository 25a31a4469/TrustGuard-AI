from sqlalchemy import Column, String, Integer, Float, Boolean, DateTime, Text, ForeignKey, JSON
from sqlalchemy.orm import relationship
from datetime import datetime, timezone
import uuid
from app.database import Base


def utcnow():
    return datetime.now(timezone.utc)


def gen_scan_id():
    return f"TG-{datetime.now(timezone.utc).strftime('%Y%m%d')}-{uuid.uuid4().hex[:6].upper()}"


class User(Base):
    __tablename__ = "users"

    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    email = Column(String, unique=True, index=True, nullable=False)
    full_name = Column(String, nullable=False)
    phone_number = Column(String, nullable=True, default="")
    role = Column(String, default="user", nullable=False)
    hashed_password = Column(String, nullable=False)
    preferred_language = Column(String, default="en", nullable=False)
    family_simple_mode = Column(Boolean, default=False, nullable=False)
    alert_threshold = Column(String, default="MEDIUM", nullable=False)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)

    scans = relationship("ScanRecord", back_populates="user")
    alerts = relationship("ThreatAlert", back_populates="user")


class ScanRecord(Base):
    __tablename__ = "scan_records"

    id = Column(String, primary_key=True, default=gen_scan_id)
    user_id = Column(String, ForeignKey("users.id"), nullable=True, index=True)
    primary_module = Column(String, nullable=False, index=True)
    input_types = Column(JSON, nullable=False, default=list)
    language = Column(String, default="en", nullable=False)
    threat_category = Column(String, nullable=False, index=True)
    risk_level = Column(String, nullable=False, index=True)  # LOW, MEDIUM, HIGH, CRITICAL
    risk_score = Column(Float, nullable=False)
    detection_confidence = Column(Float, nullable=False)
    summary = Column(Text, nullable=False)
    input_preview = Column(Text, nullable=False, default="")
    result_json = Column(JSON, nullable=False, default=dict)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False, index=True)

    user = relationship("User", back_populates="scans")
    alerts = relationship("ThreatAlert", back_populates="scan")


class ThreatAlert(Base):
    __tablename__ = "threat_alerts"

    id = Column(String, primary_key=True, default=lambda: f"ALT-{uuid.uuid4().hex[:8].upper()}")
    scan_id = Column(String, ForeignKey("scan_records.id"), nullable=True, index=True)
    user_id = Column(String, ForeignKey("users.id"), nullable=True, index=True)
    threat_type = Column(String, nullable=False)
    severity = Column(String, nullable=False, index=True)  # LOW, MEDIUM, HIGH, CRITICAL
    risk_score = Column(Float, nullable=False)
    title = Column(String, nullable=False)
    explanation = Column(Text, nullable=False)
    recommended_action = Column(Text, nullable=False)
    is_read = Column(Boolean, default=False, nullable=False)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False, index=True)

    user = relationship("User", back_populates="alerts")
    scan = relationship("ScanRecord", back_populates="alerts")


class ThreatReport(Base):
    __tablename__ = "threat_reports"

    id = Column(String, primary_key=True, default=lambda: f"REP-{uuid.uuid4().hex[:8].upper()}")
    user_id = Column(String, ForeignKey("users.id"), nullable=True, index=True)
    title = Column(String, nullable=False)
    category = Column(String, nullable=False, index=True)
    state_or_region = Column(String, nullable=False, index=True)
    city = Column(String, nullable=False)
    district = Column(String, nullable=True, default="")
    latitude = Column(Float, nullable=False)
    longitude = Column(Float, nullable=False)
    description = Column(Text, nullable=False)
    incident_date = Column(String, nullable=True)
    supporting_evidence = Column(Text, nullable=True, default="")
    reported_url = Column(String, nullable=True, default="")
    report_fingerprint = Column(String, nullable=True, default="", index=True)
    moderator_note = Column(Text, nullable=True, default="")
    source_type = Column(String, nullable=False, default="user_reported")  # user_reported | verified_reference | verified_incident
    verification_status = Column(String, nullable=False, default="unverified")  # reference_advisory | unverified | under_review | verified | rejected
    reported_at = Column(DateTime(timezone=True), default=utcnow, nullable=False, index=True)
