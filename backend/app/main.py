from collections import defaultdict
from contextlib import asynccontextmanager
import time
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.config import settings
from app.database import Base, SessionLocal, engine
from app.routers import auth_router, community_router, data_router, scan_router, system_router
from app.services.ml_trainer import model_registry
from app.services.scan_persistence import ensure_threat_report_columns, seed_reference_threat_reports


_RATE_BUCKETS: dict[str, list[float]] = defaultdict(list)


@asynccontextmanager
async def lifespan(app: FastAPI):
    Base.metadata.create_all(bind=engine)
    ensure_threat_report_columns(engine)
    model_info = model_registry.ensure_models_loaded()
    app.state.model_info = model_info
    db = SessionLocal()
    try:
        seed_reference_threat_reports(db)
    finally:
        db.close()
    yield


app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    description="Multimodal AI-Powered Cyber Safety & Threat Intelligence Platform",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins_list,
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
    allow_headers=["Authorization", "Content-Type", "Accept", "Origin", "X-Requested-With"],
)


@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    """Ensure unexpected runtime errors stay inside CORSMiddleware so browsers see JSON error details."""
    return JSONResponse(
        status_code=500,
        content={"detail": f"Internal server error during {request.url.path}: {type(exc).__name__}"},
    )


@app.middleware("http")
async def rate_limit_scan_endpoints(request: Request, call_next):
    if request.url.path.startswith("/api/scan"):
        client_ip = request.client.host if request.client else "unknown"
        now = time.time()
        window_start = now - 60.0
        timestamps = [t for t in _RATE_BUCKETS[client_ip] if t > window_start]
        if len(timestamps) >= settings.RATE_LIMIT_PER_MINUTE:
            return JSONResponse(
                status_code=429,
                content={"detail": "Rate limit exceeded for scan requests. Please wait a moment and try again."},
            )
        timestamps.append(now)
        _RATE_BUCKETS[client_ip] = timestamps
    return await call_next(request)


@app.get("/health")
@app.get("/api/health")
def health_check():
    return {
        "status": "operational",
        "app": settings.APP_NAME,
        "version": settings.APP_VERSION,
        "models": getattr(app.state, "model_info", {}),
        "supported_languages": ["en", "te", "hi", "ta", "kn", "ml", "bn"],
        "detectors": {
            "ocr": "Windows.Media.Ocr / RapidOCR",
            "audio_dsp": "PyAV + Librosa + Acoustic RandomForest + SHAP",
            "deepfake_image": "OpenCV YuNet ONNX + ELA + 2D-FFT + RandomForest + SHAP",
            "deepfake_video": "OpenCV VideoCapture + YuNet + Temporal/AV-Sync + RandomForest + SHAP",
            "qr_upi": "OpenCV QRCodeDetector + UPI URI Auditor + Safe URL Parser",
            "fake_news_and_fact_check": "TF-IDF + LogisticRegression + SHAP + Wikipedia/DDG Verification",
            "phishing_and_brand_guard": "Structural URL Classifier (SHAP) + Brand Domain Registry + TLS",
            "student_shield": "Offer Letter OCR/Forensics + Fee/Domain Fraud Rules",
            "document_forensics": "EXIF Metadata + JPEG ELA + Payment Consistency",
        },
    }


app.include_router(auth_router.router)
app.include_router(scan_router.router)
app.include_router(data_router.router)
app.include_router(community_router.router)
app.include_router(system_router.router)
