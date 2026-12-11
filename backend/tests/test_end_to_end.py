"""
Comprehensive end-to-end test suite for TRUSTGUARD AI backend.
Tests health, auth, all 7 scanner endpoints (including real WAV audio & PNG screenshot OCR),
cross-modal risk fusion, dashboard telemetry, alerts, threat map reporting, and PDF generation.
"""

import io
import math
import wave
import numpy as np
from PIL import Image, ImageDraw
from fastapi.testclient import TestClient

from app.main import app


def _make_test_wav_bytes(duration_sec: float = 2.0, freq: float = 180.0, sr: int = 16000) -> bytes:
    t = np.linspace(0, duration_sec, int(sr * duration_sec), endpoint=False)
    # Modulated speech-like tone with pauses
    envelope = 0.5 * (1.0 + np.sin(2 * np.pi * 3.0 * t))
    sig = 0.4 * envelope * np.sin(2 * np.pi * freq * t)
    pcm = (np.clip(sig, -1.0, 1.0) * 32767).astype(np.int16)
    buf = io.BytesIO()
    with wave.open(buf, "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sr)
        wf.writeframes(pcm.tobytes())
    return buf.getvalue()


def _make_test_screenshot_bytes(lines: list[str]) -> bytes:
    img = Image.new("RGB", (900, 260), (255, 255, 255))
    draw = ImageDraw.Draw(img)
    y = 30
    for ln in lines:
        draw.text((30, y), ln, fill=(10, 10, 10))
        y += 45
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return buf.getvalue()


def run_all_tests():
    with TestClient(app) as client:
        # 1. Health
        r = client.get("/api/health")
        assert r.status_code == 200, r.text
        h = r.json()
        assert h["status"] == "operational"
        print("[PASS] /api/health")

        # 2. Auth Register & Login (including phone_number and remember_me)
        email = "tester_e2e_v2@trustguard.ai"
        phone = "+91 98765 43210"
        r = client.post("/api/auth/register", json={
            "email": email,
            "full_name": "E2E Tester",
            "phone_number": phone,
            "password": "securepassword123",
            "preferred_language": "te",
        })
        if r.status_code == 400:
            r = client.post("/api/auth/login", json={
                "email": email,
                "password": "securepassword123",
                "remember_me": True,
            })
        assert r.status_code in (200, 201), r.text
        token = r.json()["access_token"]
        headers = {"Authorization": f"Bearer {token}"}

        r_login = client.post("/api/auth/login", json={
            "email": email,
            "password": "securepassword123",
            "remember_me": True,
        })
        assert r_login.status_code == 200, r_login.text
        assert r_login.json()["user"]["phone_number"] == phone

        r_me = client.get("/api/auth/me", headers=headers)
        assert r_me.status_code == 200
        assert r_me.json()["user"]["email"] == email
        assert r_me.json()["user"]["phone_number"] == phone
        print("[PASS] /api/auth/register + login (remember_me) + me (phone_number)")

        # 3. Phishing URL scan
        r = client.post("/api/scan/phishing", json={"url": "http://sbi-kyc-update.xyz/login/otp", "check_network": False}, headers=headers)
        assert r.status_code == 200, r.text
        ph = r.json()
        assert ph["risk_score"] >= 50
        assert ph["risk_level"] in ("HIGH", "CRITICAL")
        print(f"[PASS] /api/scan/phishing -> {ph['risk_level']} ({ph['risk_score']})")

        # 4. Fake News scan
        r = client.post(
            "/api/scan/fake-news",
            data={
                "headline": "BREAKING: RBI banning all 500 rupee notes tonight!!",
                "text": "Forward this to 10 WhatsApp groups before deleted! Authorities hiding the truth!",
                "check_external": "false",
            },
            headers=headers,
        )
        assert r.status_code == 200, r.text
        fn = r.json()
        assert fn["result"]["verdict"] in ("Potentially misleading", "Suspicious")
        print(f"[PASS] /api/scan/fake-news -> {fn['result']['verdict']} ({fn['risk_score']})")

        # 4b. Fake News PNG & JPG Image OCR Upload scans
        fn_png = _make_test_screenshot_bytes(["BREAKING: RBI banning 500 rupee notes tonight!", "Forward to 10 WhatsApp groups before deleted!"])
        r_fn_png = client.post(
            "/api/scan/fake-news",
            data={"language": "en", "check_external": "false"},
            files={"image": ("news_claim.png", fn_png, "image/png")},
            headers=headers,
        )
        assert r_fn_png.status_code == 200, r_fn_png.text
        assert r_fn_png.json()["result"]["ocr"]["success"] is True

        jpg_img = Image.open(io.BytesIO(fn_png)).convert("RGB")
        jpg_buf = io.BytesIO()
        jpg_img.save(jpg_buf, format="JPEG", quality=92)
        r_fn_jpg = client.post(
            "/api/scan/fake-news",
            data={"language": "en", "check_external": "false"},
            files={"image": ("news_claim.jpg", jpg_buf.getvalue(), "image/jpeg")},
            headers=headers,
        )
        assert r_fn_jpg.status_code == 200, r_fn_jpg.text
        print("[PASS] /api/scan/fake-news PNG + JPG image OCR uploads")

        # 5. Deepfake Audio scan
        wav_bytes = _make_test_wav_bytes()
        r = client.post(
            "/api/scan/deepfake-audio",
            files={"audio": ("sample_call.wav", wav_bytes, "audio/wav")},
            data={
                "language": "en",
                "transcript_override": "Mom I lost my phone at the hospital, send 25000 urgently to my friend UPI.",
            },
            headers=headers,
        )
        assert r.status_code == 200, r.text
        au = r.json()
        assert au["result"]["voice_impersonation"]["warning_triggered"] is True
        assert len(au["result"]["waveform"]) > 20
        print(f"[PASS] /api/scan/deepfake-audio -> {au['result']['classification']} (combined {au['risk_score']})")

        # 6. Scam Chat with screenshot OCR
        png_bytes = _make_test_screenshot_bytes([
            "SBI ALERT: Your account will be blocked today.",
            "Click http://sbi-kyc-verify.xyz and enter OTP now.",
        ])
        r = client.post(
            "/api/scan/scam-chat",
            files={"image": ("chat.png", png_bytes, "image/png")},
            data={"text": "Please reply with 6-digit OTP immediately"},
            headers=headers,
        )
        assert r.status_code == 200, r.text
        sc = r.json()
        assert sc["risk_score"] >= 50
        print(f"[PASS] /api/scan/scam-chat -> {sc['risk_level']} ({sc['risk_score']})")

        # 7. Document Verifier
        doc_bytes = _make_test_screenshot_bytes(["UPI Payment Pending", "Amount Rs 5000"])
        r = client.post(
            "/api/scan/document",
            files={"image": ("receipt.png", doc_bytes, "image/png")},
            data={"doc_type": "payment"},
            headers=headers,
        )
        assert r.status_code == 200, r.text
        doc_res = r.json()
        assert "forensics_ela" in doc_res["result"]
        print(f"[PASS] /api/scan/document -> {doc_res['risk_level']} ({doc_res['risk_score']})")

        # 8. Regional AI (Telugu)
        r = client.post(
            "/api/scan/regional",
            data={"text": "మీ బ్యాంక్ ఖాతా బ్లాక్ అవుతుంది, వెంటనే OTP చెప్పండి", "target_language": "te"},
            headers=headers,
        )
        assert r.status_code == 200, r.text
        reg = r.json()
        assert reg["result"]["detected_language"] == "te"
        print(f"[PASS] /api/scan/regional -> {reg['result']['detected_language_name']} ({reg['risk_score']})")

        # 9. Multimodal Combined Scan (Text + URL + Image + Audio)
        r = client.post(
            "/api/scan/multimodal",
            data={
                "text": "Your bank account will be blocked today. Enter your OTP.",
                "url": "http://hdfc-kyc-urgent.xyz/verify",
                "language": "te",
            },
            files={
                "image": ("wa.png", png_bytes, "image/png"),
                "audio": ("voice.wav", wav_bytes, "audio/wav"),
            },
            headers=headers,
        )
        assert r.status_code == 200, r.text
        mm = r.json()
        assert len(mm["input_types"]) == 4
        assert mm["risk_level"] in ("HIGH", "CRITICAL")
        mm_id = mm["id"]
        print(f"[PASS] /api/scan/multimodal (4 modalities) -> {mm['risk_level']} ({mm['risk_score']}) ID={mm_id}")

        # 10. PDF Report Generation
        r_pdf = client.get(f"/api/scans/{mm_id}/pdf", headers=headers)
        assert r_pdf.status_code == 200
        assert r_pdf.headers["content-type"] == "application/pdf"
        assert r_pdf.content.startswith(b"%PDF")
        print(f"[PASS] /api/scans/{mm_id}/pdf ({len(r_pdf.content)} bytes)")

        # 11. Dashboard Stats & History & Alerts
        r_dash = client.get("/api/dashboard/stats", headers=headers)
        assert r_dash.status_code == 200
        assert r_dash.json()["total_scans"] >= 7
        print(f"[PASS] /api/dashboard/stats -> total_scans={r_dash.json()['total_scans']}")

        r_hist = client.get("/api/scans?risk_level=ALL&sort=newest", headers=headers)
        assert r_hist.status_code == 200
        assert r_hist.json()["total"] >= 7
        print("[PASS] /api/scans")

        # 12. Threat Map GET, Filters & POST (Unverified User Submission)
        r_map = client.get("/api/threat-map")
        assert r_map.status_code == 200
        map_data = r_map.json()
        assert map_data["verified_reference_count"] >= 8
        assert len(map_data["available_states"]) >= 20
        assert "most_common_category" in map_data["region_stats"][0]
        assert "earliest_date" in map_data["region_stats"][0]

        r_filt = client.get("/api/threat-map?category=upi_scam&source_type=verified_reference")
        assert r_filt.status_code == 200
        assert all(rep["category"] == "upi_scam" for rep in r_filt.json()["reports"])

        r_rep = client.post("/api/threat-map/report", json={
            "title": "Test UPI QR Refund Attempt",
            "category": "upi_scam",
            "state": "Telangana",
            "district": "Hyderabad",
            "incident_date": "2026-12-10",
            "description": "Scammer sent QR code claiming refund credit.",
            "supporting_evidence": "upi://pay?pa=scammer@okaxis",
        })
        assert r_rep.status_code == 200, r_rep.text
        rep_json = r_rep.json()
        assert rep_json["source_type"] == "user_reported"
        assert rep_json["verification_status"] == "unverified"
        print("[PASS] /api/threat-map + filters + state stats + unverified user report")

        # 13. Localized AI Output (Hindi & Telugu) + Localized PDF
        r_hi = client.post(
            "/api/scan/phishing",
            json={"url": "http://sbi-kyc-update.xyz/login/otp", "check_network": False, "language": "hi"},
            headers=headers,
        )
        assert r_hi.status_code == 200, r_hi.text
        hi_json = r_hi.json()
        assert hi_json["language"] == "hi"
        assert hi_json["result"]["localization"]["language"] == "hi"
        r_hi_pdf = client.get(f"/api/scans/{hi_json['id']}/pdf?lang=hi", headers=headers)
        assert r_hi_pdf.status_code == 200 and r_hi_pdf.content.startswith(b"%PDF")
        print(f"[PASS] Multilingual AI (hi) + Unicode PDF ({len(r_hi_pdf.content)} bytes)")

        r_te_pdf = client.get(f"/api/scans/{mm_id}/pdf?lang=te", headers=headers)
        assert r_te_pdf.status_code == 200 and r_te_pdf.content.startswith(b"%PDF")
        print(f"[PASS] Multilingual PDF (te) ({len(r_te_pdf.content)} bytes)")

        # 14. Phase 1-4 Feature Expansion Checks (QR/UPI, Deepfake Image/Video, Fact Check, StudentShield, BrandGuard, Assistant, Community, Model Eval, System Health)
        import qrcode, cv2, tempfile, os
        qr_img = qrcode.make("upi://pay?pa=fraudkyc@ybl&pn=RBI%20KYC&am=5000&tn=Claim%20cashback")
        qbuf = io.BytesIO()
        qr_img.save(qbuf, format="PNG")
        r_qr = client.post("/api/scan/qr-upi", files={"image": ("qr.png", qbuf.getvalue(), "image/png")}, data={"language": "en"}, headers=headers)
        assert r_qr.status_code == 200 and r_qr.json()["risk_score"] >= 50
        print(f"[PASS] /api/scan/qr-upi -> {r_qr.json()['risk_level']} ({r_qr.json()['risk_score']})")

        df_img = _make_test_screenshot_bytes(["Deepfake Forensics Sample Check"])
        r_dfi = client.post("/api/scan/deepfake-image", files={"image": ("face.png", df_img, "image/png")}, data={"language": "en"}, headers=headers)
        assert r_dfi.status_code == 200 and r_dfi.json()["result"]["shap_explanation"]["shap_supported"] is True
        print(f"[PASS] /api/scan/deepfake-image -> {r_dfi.json()['result']['verdict']} (SHAP ok)")

        with tempfile.NamedTemporaryFile(suffix=".mp4", delete=False) as tf:
            vpath = tf.name
        try:
            vw = cv2.VideoWriter(vpath, cv2.VideoWriter_fourcc(*"mp4v"), 10.0, (160, 120))
            for i in range(10):
                vw.write(np.full((120, 160, 3), (40 + i * 12, 90, 175), dtype=np.uint8))
            vw.release()
            vid_bytes = open(vpath, "rb").read()
        finally:
            if os.path.exists(vpath):
                os.unlink(vpath)
        r_vid = client.post("/api/scan/deepfake-video", files={"video": ("clip.mp4", vid_bytes, "video/mp4")}, data={"language": "en"}, headers=headers)
        assert r_vid.status_code == 200 and len(r_vid.json()["result"]["sampled_frames"]) >= 5
        print(f"[PASS] /api/scan/deepfake-video -> {r_vid.json()['result']['verdict']} ({len(r_vid.json()['result']['sampled_frames'])} frames)")

        r_fc = client.post("/api/scan/fact-check", json={"text": "RBI banned 500 notes tonight! Forward now.", "external_lookup": False, "language": "en"}, headers=headers)
        assert r_fc.status_code == 200 and r_fc.json()["result"]["preliminary_analysis_only"] is True
        print(f"[PASS] /api/scan/fact-check -> {r_fc.json()['result']['overall_verdict']}")

        r_st = client.post("/api/scan/student-shield", data={"category": "Internships", "company_or_institution": "Infosys", "recruiter_email": "hr.infosys@gmail.com", "text": "Pay Rs 1499 registration fee urgently!", "language": "en"}, headers=headers)
        assert r_st.status_code == 200 and r_st.json()["risk_score"] >= 50
        print(f"[PASS] /api/scan/student-shield -> {r_st.json()['risk_level']} ({r_st.json()['risk_score']})")

        r_bg = client.post("/api/scan/brand-guard", data={"url": "http://onlinesbi-kyc.xyz/login", "brand_name": "SBI", "language": "en"}, headers=headers)
        assert r_bg.status_code == 200 and r_bg.json()["result"]["affiliation_verified"] is False
        print(f"[PASS] /api/scan/brand-guard -> {r_bg.json()['result']['suspected_brand']} ({r_bg.json()['risk_level']})")

        r_as = client.post("/api/scan/assistant", json={"message": "Clicked http://hdfc-kyc.xyz and shared OTP", "language": "en"})
        assert r_as.status_code == 200 and len(r_as.json()["live_scans"]) >= 1
        print(f"[PASS] /api/scan/assistant -> {len(r_as.json()['live_scans'])} live detector scan(s)")

        # Community privacy redaction + duplicate detection + RBAC check on diagnostics
        uniq_desc = f"Fake recruiter called 9876543210 asking Rs 2500 UPI test_{os.getpid()}"
        r_comm1 = client.post("/api/community/reports", json={"category": "fake_job", "state_or_region": "Telangana", "district": "Hyderabad", "description": uniq_desc}, headers=headers)
        assert r_comm1.status_code == 201 and "9876543210" not in r_comm1.json()["report"]["description"]
        r_comm2 = client.post("/api/community/reports", json={"category": "fake_job", "state_or_region": "Telangana", "district": "Hyderabad", "description": uniq_desc}, headers=headers)
        assert r_comm2.status_code == 201 and r_comm2.json()["duplicate_detected"] is True
        print("[PASS] /api/community/reports privacy redaction & duplicate prevention")

        r_diag_forbid = client.get("/api/system/diagnostics", headers=headers)
        assert r_diag_forbid.status_code == 403
        r_evals = client.get("/api/system/evaluations")
        assert r_evals.status_code == 200 and len(r_evals.json()["models"]) == 5
        r_sys_h = client.get("/api/system/health")
        assert r_sys_h.status_code == 200 and len(r_sys_h.json()["services"]) >= 8
        print("[PASS] /api/system/evaluations (5 models) + /api/system/health + diagnostics RBAC (403 non-admin)")

        print("\nALL END-TO-END BACKEND TESTS PASSED!")


if __name__ == "__main__":
    run_all_tests()
