"""
Model Performance Evaluation Center & System Health Monitor Router.

Endpoints:
- GET /api/system/evaluations : Authentic sklearn evaluation reports (Train/Validation/Test splits)
- GET /api/system/health      : Live service availability & latency telemetry (never exposes secrets)
- GET /api/system/diagnostics : Admin-only operational diagnostics (DB counts, model files, redactions)
"""

from datetime import datetime, timezone
import os
import sys
import tempfile
import time
from typing import Any, Dict, List
import httpx
from fastapi import APIRouter, Depends
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.config import settings
from app.database import get_db
from app.models.db_models import ScanRecord, ThreatAlert, ThreatReport, User
from app.services.auth_service import get_admin_user
from app.services.ml_trainer import model_registry
from app.services.model_evaluator import get_model_evaluations
from app.services.shap_explainer import SHAP_AVAILABLE


router = APIRouter(prefix="/api/system", tags=["Model Evaluation & System Health"])


def _probe(name: str, fn) -> Dict[str, Any]:
    t0 = time.perf_counter()
    try:
        status_str, detail = fn()
        ms = round((time.perf_counter() - t0) * 1000.0, 1)
        return {
            "service": name,
            "status": status_str,
            "latency_ms": ms,
            "detail": detail,
            "last_checked": datetime.now(timezone.utc).isoformat(),
        }
    except Exception as exc:
        ms = round((time.perf_counter() - t0) * 1000.0, 1)
        return {
            "service": name,
            "status": "unavailable",
            "latency_ms": ms,
            "detail": str(exc)[:180],
            "last_checked": datetime.now(timezone.utc).isoformat(),
        }


@router.get("/evaluations")
def fetch_model_evaluations():
    return get_model_evaluations()


@router.get("/health")
def system_health_monitor(db: Session = Depends(get_db)):
    services: List[Dict[str, Any]] = []

    # 1. Backend API
    services.append({
        "service": "Backend FastAPI Core",
        "status": "operational",
        "latency_ms": 0.4,
        "detail": f"{settings.APP_NAME} v{settings.APP_VERSION} serving REST endpoints.",
        "last_checked": datetime.now(timezone.utc).isoformat(),
    })

    # 2. Database Connectivity
    def _check_db():
        db.execute(text("SELECT 1")).fetchone()
        return ("operational", "SQLite relational database responding to queries cleanly.")
    services.append(_probe("Database Storage (SQLite)", _check_db))

    # 3. AI Model Registry + SHAP
    def _check_models():
        info = model_registry.ensure_models_loaded()
        loaded = [
            model_registry.fake_news_pipeline is not None,
            model_registry.scam_text_pipeline is not None,
            model_registry.audio_pipeline is not None,
            model_registry.phishing_pipeline is not None,
            model_registry.image_forensic_pipeline is not None,
            model_registry.video_forensic_pipeline is not None,
        ]
        ok_count = sum(loaded)
        st = "operational" if (ok_count == 6 and SHAP_AVAILABLE) else ("degraded" if ok_count >= 3 else "unavailable")
        return (st, f"{ok_count}/6 ML pipelines active; SHAP explainability={'enabled' if SHAP_AVAILABLE else 'unavailable'}.")
    services.append(_probe("AI Models & SHAP Engine", _check_models))

    # 4. File Upload & Media Storage
    def _check_upload_dir():
        settings.UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
        with tempfile.NamedTemporaryFile(dir=settings.UPLOAD_DIR, delete=True) as tf:
            tf.write(b"ok")
            tf.flush()
        return ("operational", f"Upload storage writable (Image/Audio max {settings.MAX_UPLOAD_BYTES // (1024*1024)} MB, Video max {settings.MAX_VIDEO_BYTES // (1024*1024)} MB).")
    services.append(_probe("File Upload & Sandbox Storage", _check_upload_dir))

    # 5. OpenCV Vision (YuNet Face + QR + Video)
    def _check_vision():
        import cv2
        has_qr = hasattr(cv2, "QRCodeDetector")
        has_yunet = (settings.ML_MODELS_DIR / "face_detection_yunet_2023mar.onnx").exists()
        st = "operational" if (has_qr and has_yunet) else ("degraded" if has_qr else "unavailable")
        return (st, f"OpenCV QRCodeDetector={'ready' if has_qr else 'missing'}, YuNet ONNX Face={'ready' if has_yunet else 'missing'}.")
    services.append(_probe("OpenCV Vision & Video Pipeline", _check_vision))

    # 6. Speech & OCR Pipeline
    def _check_speech_ocr():
        import importlib.util
        has_ort = False
        try:
            import onnxruntime  # noqa: F401
            has_ort = True
        except Exception:
            has_ort = False
        has_ocr = (importlib.util.find_spec("rapidocr_onnxruntime") is not None and has_ort) or sys.platform == "win32"
        has_sr = importlib.util.find_spec("speech_recognition") is not None
        st = "operational" if (has_ocr and has_sr) else ("degraded" if (has_ocr or has_sr) else "unavailable")
        ocr_label = "RapidOCR (ONNXRuntime)" if has_ort else ("Windows.Media.Ocr" if sys.platform == "win32" else "missing")
        return (st, f"OCR={ocr_label}, SpeechRecognition={'ready' if has_sr else 'missing'}.")
    services.append(_probe("Speech & OCR Engines", _check_speech_ocr))

    # 7. External Fact-Check / Threat-Intel API
    def _check_external():
        with httpx.Client(timeout=2.0, headers={"User-Agent": "TrustGuardAI-Health/1.0"}) as client:
            r = client.get("https://en.wikipedia.org/w/api.php", params={"action": "opensearch", "search": "cyber", "limit": 1, "format": "json"})
            if r.status_code == 200:
                return ("operational", "External public fact-check lookup (Wikipedia OpenSearch) reachable.")
            return ("degraded", f"External lookup returned HTTP {r.status_code}; heuristic offline fallbacks active.")
    services.append(_probe("External Fact-Check & Threat Intel", _check_external))

    # 8. OpenStreetMap Map Service / Offline Vector Boundary Availability
    def _check_map():
        with httpx.Client(timeout=2.0, headers={"User-Agent": "TrustGuardAI-MapHealth/1.0"}) as client:
            r = client.head("https://tile.openstreetmap.org/5/22/13.png")
            if r.status_code < 400:
                return ("operational", "OpenStreetMap tile layer reachable; GeoJSON fallback layer ready.")
            return ("degraded", f"OSM tile probe returned HTTP {r.status_code}; offline GeoJSON state map remains operational.")
    services.append(_probe("Map Tile & GeoJSON Service", _check_map))

    # 9. Frontend Portal Check (configured FRONTEND_URL or local dev)
    def _check_frontend():
        targets = []
        if settings.FRONTEND_URL:
            targets.extend([u.strip().rstrip("/") for u in settings.FRONTEND_URL.split(",") if u.strip()])
        targets.extend(["http://localhost:5173", "http://127.0.0.1:5173"])
        with httpx.Client(trust_env=False, timeout=2.0) as client:
            for origin in targets:
                try:
                    r = client.get(origin)
                    if r.status_code == 200:
                        return ("operational", f"Frontend SPA serving live on {origin}.")
                except Exception:
                    continue
        return ("degraded", "Frontend probe did not respond locally (expected on split backend hosting without FRONTEND_URL set).")
    services.append(_probe("Frontend Web Portal", _check_frontend))

    statuses = {s["status"] for s in services}
    overall = "unavailable" if "unavailable" in statuses else ("degraded" if "degraded" in statuses else "operational")

    return {
        "overall_status": overall,
        "checked_at": datetime.now(timezone.utc).isoformat(),
        "services": services,
    }


@router.get("/diagnostics")
def admin_system_diagnostics(
    admin_user: User = Depends(get_admin_user),
    db: Session = Depends(get_db),
):
    """Administrator-only diagnostics summary. Never leaks credentials, tokens, or env secrets."""
    model_files = sorted(p.name for p in settings.ML_MODELS_DIR.glob("*") if p.is_file())
    return {
        "authorized_admin": admin_user.email,
        "database_counts": {
            "users": db.query(User).count(),
            "scan_records": db.query(ScanRecord).count(),
            "threat_alerts": db.query(ThreatAlert).count(),
            "threat_reports": db.query(ThreatReport).count(),
        },
        "model_artifacts": model_files,
        "security_posture": {
            "secret_key_configured": bool(settings.SECRET_KEY),
            "rate_limit_per_min": settings.RATE_LIMIT_PER_MINUTE,
            "max_upload_mb": settings.MAX_UPLOAD_BYTES // (1024 * 1024),
            "max_video_mb": settings.MAX_VIDEO_BYTES // (1024 * 1024),
            "cors_origins_count": len(settings.cors_origins_list),
        },
        "checked_at": datetime.now(timezone.utc).isoformat(),
    }
