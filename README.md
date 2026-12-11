# TRUSTGUARD AI

**Tagline:** *One Platform. Multiple Threats. Smarter Protection.*

TRUSTGUARD AI is a multimodal AI-powered cyber safety and threat intelligence platform built with **React + TypeScript + Tailwind CSS + Framer Motion + Recharts + Leaflet** on the frontend and **FastAPI + SQLAlchemy + Scikit-learn + SHAP + Librosa + PyAV + RapidOCR/Windows OCR + OpenCV + ReportLab** on the backend.

## Core Modules & Pages
1. **Landing Page** (`/`) — Platform overview, workflows, and multilingual threat capabilities.
2. **Authentication** (`/login`, `/register`) — PBKDF2-HMAC-SHA256 password hashing & JWT bearer sessions.
3. **Main Dashboard** (`/dashboard`) — Database-derived telemetry, Recharts analytics, quick scanner, and alerts.
4. **Multimodal Threat Scanner** (`/scanner`) — Unified Text + Audio + Image/OCR + Video + URL cross-modal risk fusion.
5. **Fake News Detector** (`/fake-news`) & **AI Fact Checker** (`/fact-checker`) — TF-IDF ML (with SHAP), claim extraction, and read-only reference verification.
6. **Deepfake Audio & Voice Impersonation** (`/deepfake-audio`) — Librosa MFCC/spectral/pitch DSP + acoustic RandomForest (SHAP) + STT + caller impersonation guard.
7. **Deepfake Image Detector** (`/deepfake-image`) & **Deepfake Video Analyzer** (`/deepfake-video`) — OpenCV YuNet ONNX face detection, JPEG ELA, 2D-FFT spectral checks, keyframe timeline, and PyAV audio-visual alignment.
8. **Phishing URL Scanner** (`/phishing`) & **BrandGuard AI** (`/brand-guard`) — Safe URL parsing, brand registry checks, typosquatting detection, and passive SSRF-guarded TLS checks.
9. **QR & UPI Security Scanner** (`/qr-upi`) — OpenCV `QRCodeDetector` + read-only `upi://pay` URI fraud auditor.
10. **Scam Conversation Analyzer** (`/scam-chat`) & **Document Verifier** (`/document-verifier`) — Line-by-line chat forensics, OCR, EXIF, ELA, and UPI receipt checks.
11. **StudentShield AI** (`/student-shield`) & **TrustGuard Assistant** (`/assistant`) — Student internship/scholarship scam verification and context-aware conversational scam triage with voice input.
12. **AI Evidence Center** (`/evidence`), **Model Evaluation** (`/model-evaluation`), & **API Health Monitor** (`/system-health`) — SHAP feature attributions, stratified sklearn metrics, and role-gated diagnostics.
13. **Regional Language AI** (`/regional-ai`) & **Family Safety Shield** (`/family-safety`) — Support across English, Telugu, Hindi, Tamil, Kannada, Malayalam, and Bengali.
14. **Community Reports** (`/community-reports`) & **India Threat Map** (`/threat-map`) — Privacy-redacted citizen reporting and interactive Leaflet map separating reference advisories from unverified reports.
15. **Scan History & PDF Reports** (`/history`) & **Settings** (`/settings`) — Persistent scan archive and ReportLab PDF exports.

---

## Running Locally
Run `.\start.ps1` from the project root, or start each service manually:

### Backend
```powershell
cd backend
.\.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

### Frontend
```powershell
cd frontend
npm run dev
```

---

## Production Deployment on Render

TRUSTGUARD AI deploys on Render using two separate services (configured via [`render.yaml`](render.yaml) or manually in the Render Dashboard):

### Service 1: Backend (Render Web Service — Python)
- **Root Directory**: `backend`
- **Runtime**: `Python 3` (`PYTHON_VERSION=3.12.8`)
- **Build Command**: `pip install -r requirements.txt`
- **Start Command**: `uvicorn app.main:app --host 0.0.0.0 --port $PORT`
- **Health Check Path**: `/api/health`
- **Environment Variables**:
  - `TRUSTGUARD_SECRET_KEY`: Random long secret string for JWT signing
  - `FRONTEND_URL`: Exact live URL of your Render Static Site (copy from Render Dashboard once created)
  - `CORS_ORIGINS`: Same live Render Static Site URL (or comma-separated origins)
  - `DATABASE_URL` *(optional)*: Defaults to SQLite (`sqlite:///./trustguard.db`); attach a Render PostgreSQL URL for persistent cloud DB storage

### Service 2: Frontend (Render Static Site)
- **Root Directory**: `frontend`
- **Build Command**: `npm install && npm run build`
- **Publish Directory**: `dist`
- **SPA Rewrite Rule**: Source `/*` -> Destination `/index.html` -> Action `Rewrite` (configured in `render.yaml` and `frontend/public/_redirects`)
- **Environment Variables**:
  - `NODE_VERSION`: `20.18.0`
  - `VITE_API_BASE_URL`: Exact live URL of your Render Backend Web Service (copy from Render Dashboard once deployed)
