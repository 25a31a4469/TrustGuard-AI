# TRUSTGUARD AI

**Tagline:** *One Platform. Multiple Threats. Smarter Protection.*

TRUSTGUARD AI is a multimodal AI-powered cyber safety and threat intelligence platform built with **React + TypeScript + Tailwind CSS + Framer Motion + Recharts + Leaflet** on the frontend and **FastAPI + SQLAlchemy + Scikit-learn + Librosa + PyAV + RapidOCR/Windows OCR + OpenCV + ReportLab** on the backend.

## Features & Pages
1. **Landing Page** (`/`) — Platform architecture overview and 12 feature cards.
2. **Authentication** (`/auth`) — PBKDF2-HMAC-SHA256 password hashing & JWT bearer sessions.
3. **Main Dashboard** (`/dashboard`) — Database-derived telemetry, Recharts analytics, quick scanner, and real alerts.
4. **Multimodal Threat Scanner** (`/scanner`) — Unified Text + Audio + Image/OCR + URL cross-modal risk fusion.
5. **Fake News Detector** (`/fake-news`) — TF-IDF ML + linguistic manipulation rules + sentence highlighting + Wikipedia context.
6. **Deepfake Audio & Voice Impersonation** (`/deepfake-audio`) — Librosa MFCC/spectral/pitch DSP + acoustic RandomForest + speech transcription + family impersonation guard.
7. **Phishing URL Scanner** (`/phishing`) — Safe URL parser, brand typosquatting detection, IDN homographs, and SSRF-protected passive TLS checks.
8. **Scam Conversation Analyzer** (`/scam-chat`) — Line-by-line chat & OCR screenshot forensics + embedded URL scanning.
9. **Fake Screenshot & Document Verifier** (`/document-verifier`) — OCR + EXIF metadata tool detection + JPEG Error Level Analysis (ELA) + 12-digit UTR checks.
10. **Regional Language AI** (`/regional-ai`) — English, Telugu, Hindi, Tamil, Kannada, Malayalam & Bengali support with voice guidance.
11. **AI Evidence Explanation Center** (`/evidence`) — Explainable AI breakdown distinguishing signal confidence from fraud likelihood.
12. **Family Cyber Safety Center** (`/family-safety`) — Senior-friendly Simple Mode, Telugu audio guidance, and family report sharing.
13. **India Threat Intelligence Map** (`/threat-map`) — Interactive Leaflet map separating verified reference advisories from user-reported incidents.
14. **Scan History & PDF Reports** (`/history`) — Search/filter/sort persisted scans and export ReportLab PDF reports.
15. **User Profile & Settings** (`/settings`) — Language/mode preferences, password management, and live engine status.

## Running Locally
Run `.\start.ps1` from the project root, or start each service manually:

### Backend
```powershell
cd backend
$env:PYTHONPATH="."
.\.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

### Frontend
```powershell
cd frontend
npm run dev
```
