"""
QR Code & UPI Security Scanner for TRUSTGUARD AI.

Capabilities:
1. Decodes QR codes from uploaded/captured images using OpenCV QRCodeDetector
   (multi-pass raw / grayscale / CLAHE / upscaled detection).
2. Parses `upi://pay?...` URIs and extracts `pa` (VPA handle), `pn` (Payee Name),
   `am` (Amount), `cu` (Currency), `tn` (Note), `tr` (Ref), `mc`, `mode`, `url`.
3. Identifies phishing/lure/impersonation patterns in UPI notes, payee handles, and embedded URLs.
4. Delegates embedded URLs safely to `analyze_url` (SSRF-guarded, never opens links).

CRITICAL SECURITY POLICY:
- NEVER initiates UPI transactions or payment intents.
- NEVER automatically opens decoded URLs.
"""

from typing import Any, Dict, List, Optional
from urllib.parse import parse_qs, urlparse
import re
import cv2
import numpy as np

from app.detectors.phishing_detector import analyze_url


TRUSTED_UPI_PSP_HANDLES = {
    "oksbi", "okicici", "okhdfcbank", "okaxis", "ybl", "ibl", "axl",
    "paytm", "ptyes", "ptaxis", "pthdfc", "ptsbi", "apl", "rapl", "icici", "sbi", "hdfcbank",
    "upi", "fbl", "waicici", "wahdfcbank", "wasbi", "jupiteraxis",
}

SUSPICIOUS_UPI_NOTE_TERMS = [
    ("refund", "Refund lure in UPI note (scammers trick victims into scanning QR to 'receive' a refund)", 28),
    ("cashback", "Cashback / reward claim in payment URI (UPI QRs authorize DEBITS, not incoming cashback)", 30),
    ("lottery", "Lottery / prize fee demand", 32),
    ("prize", "Prize release lure", 28),
    ("kyc", "KYC verification payment demand", 30),
    ("unblock", "Account unblock fee lure", 28),
    ("verify", "Verification fee pressure", 20),
    ("urgent", "Urgency framing in transaction note", 18),
    ("fine", "Fake traffic/cyber fine pressure", 24),
    ("olx", "Marketplace buyer/seller QR scam pattern", 22),
    ("otp", "Mentions OTP alongside payment URI", 26),
]

INSTITUTION_IMPERSONATION_KEYWORDS = [
    "rbi", "reserve bank", "sbi kyc", "hdfc kyc", "income tax", "cyber police",
    "cbi", "trai", "customs", "aadhaar", "epfo", "pm yojana", "kbc", "indian army",
]


def _decode_qr_from_bytes(image_bytes: bytes) -> Dict[str, Any]:
    arr = np.frombuffer(image_bytes, dtype=np.uint8)
    img = cv2.imdecode(arr, cv2.IMREAD_COLOR)
    if img is None:
        return {"decoded": False, "payload": "", "error": "Unable to decode uploaded image bytes."}

    det = cv2.QRCodeDetector()
    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    clahe = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8)).apply(gray)
    upscaled = cv2.resize(gray, None, fx=2.0, fy=2.0, interpolation=cv2.INTER_CUBIC)

    for label, candidate in [("original", img), ("grayscale", gray), ("clahe", clahe), ("upscaled_2x", upscaled)]:
        try:
            text, pts, _ = det.detectAndDecode(candidate)
            if text and text.strip():
                return {"decoded": True, "payload": text.strip(), "method": f"OpenCV QRCodeDetector ({label})"}
        except Exception:
            continue

    return {"decoded": False, "payload": "", "error": "No readable QR code detected in the image. Ensure the QR square is sharp and centered."}


def analyze_qr_and_upi(
    *,
    image_bytes: Optional[bytes] = None,
    payload_text: Optional[str] = None,
    filename: Optional[str] = None,
) -> Dict[str, Any]:
    decoded_info: Dict[str, Any] = {"decoded_from_image": False, "method": "Direct pasted payload"}
    raw_payload = (payload_text or "").strip()

    if image_bytes:
        dec = _decode_qr_from_bytes(image_bytes)
        if not dec["decoded"]:
            if not raw_payload:
                return {"success": False, "error": dec.get("error", "No QR code found in image.")}
        else:
            raw_payload = dec["payload"]
            decoded_info = {"decoded_from_image": True, "method": dec["method"], "filename": filename}

    if not raw_payload:
        return {"success": False, "error": "Upload a QR image or paste a UPI URI / payment link to scan."}

    indicators: List[Dict[str, Any]] = []
    risk_score = 0.0
    payload_type = "text_payload"
    upi_details: Optional[Dict[str, Any]] = None
    url_analysis: Optional[Dict[str, Any]] = None

    lower_payload = raw_payload.lower()

    # 1. UPI Payment URI Detection (upi://pay?...)
    if lower_payload.startswith("upi://"):
        payload_type = "upi_payment_uri"
        parsed = urlparse(raw_payload)
        qs = {k.lower(): v[0] for k, v in parse_qs(parsed.query, keep_blank_values=True).items() if v}
        pa = qs.get("pa", "").strip()
        pn = qs.get("pn", "").strip()
        am = qs.get("am", "").strip()
        tn = qs.get("tn", "").strip()
        mc = qs.get("mc", "").strip()
        mode = qs.get("mode", "").strip()
        embedded_url = qs.get("url", "").strip()

        upi_details = {
            "action": parsed.netloc or "pay",
            "payee_vpa": pa or None,
            "payee_name": pn or None,
            "amount": am or None,
            "currency": qs.get("cu", "INR"),
            "transaction_note": tn or None,
            "merchant_code": mc or None,
            "mode": mode or None,
            "embedded_url": embedded_url or None,
        }

        if not pa or "@" not in pa:
            risk_score += 26.0
            indicators.append({
                "indicator": "Malformed or missing UPI Payee VPA (`pa`)",
                "detail": "UPI payment URI lacks a valid handle@bank identifier.",
                "severity": "HIGH",
            })
        else:
            vpa_user, vpa_handle = pa.lower().split("@", 1)
            if vpa_handle not in TRUSTED_UPI_PSP_HANDLES:
                risk_score += 18.0
                indicators.append({
                    "indicator": "Unfamiliar UPI PSP bank handle",
                    "detail": f"Payee handle '@{vpa_handle}' is outside common NPCI/PSP suffixes; verify bank handle carefully.",
                    "severity": "MEDIUM",
                })
            # Personal handle pretending to be institution/government
            combined_identity = f"{pn} {vpa_user}".lower()
            for inst in INSTITUTION_IMPERSONATION_KEYWORDS:
                if inst in combined_identity and not mc:
                    risk_score += 34.0
                    indicators.append({
                        "indicator": "Official / institution impersonation without verified merchant code",
                        "detail": f"Payee label references '{inst.upper()}' while lacking a verified merchant category code (`mc`).",
                        "severity": "CRITICAL",
                    })
                    break

        combined_note = f"{pn} {tn} {pa}".lower()
        for kw, reason, weight in SUSPICIOUS_UPI_NOTE_TERMS:
            if kw in combined_note:
                risk_score += weight
                indicators.append({
                    "indicator": f"Suspicious UPI term: '{kw}'",
                    "detail": reason,
                    "severity": "HIGH" if weight >= 26 else "MEDIUM",
                })

        if am:
            try:
                amt_val = float(am)
                if amt_val >= 10000:
                    risk_score += 14.0
                    indicators.append({
                        "indicator": "Pre-filled high payment amount",
                        "detail": f"QR locks a transfer of Rs {amt_val:,.2f}. Never authorize if expecting to RECEIVE funds.",
                        "severity": "HIGH",
                    })
            except ValueError:
                risk_score += 16.0
                indicators.append({
                    "indicator": "Invalid numeric amount parameter",
                    "detail": f"Amount '{am}' in UPI URI is malformed.",
                    "severity": "MEDIUM",
                })

        if embedded_url:
            url_analysis = analyze_url(embedded_url, check_network=True)

    # 2. URL QR / Payment Link Detection
    elif re.match(r"^https?://", lower_payload) or re.match(r"^[a-z0-9.-]+\.[a-z]{2,}(/|$)", lower_payload):
        payload_type = "url_qr"
        target_url = raw_payload if lower_payload.startswith(("http://", "https://")) else f"http://{raw_payload}"
        url_analysis = analyze_url(target_url, check_network=True)
    else:
        # Generic text QR: still inspect if phishing keywords or URLs exist inside
        urls = re.findall(r"https?://[^\s]+", raw_payload, flags=re.IGNORECASE)
        if urls:
            payload_type = "text_with_url"
            url_analysis = analyze_url(urls[0], check_network=True)
        for kw, reason, weight in SUSPICIOUS_UPI_NOTE_TERMS:
            if kw in lower_payload:
                risk_score += weight * 0.8
                indicators.append({
                    "indicator": f"Suspicious QR text indicator: '{kw}'",
                    "detail": reason,
                    "severity": "MEDIUM",
                })

    if url_analysis and url_analysis.get("success"):
        u_score = float(url_analysis["risk_score"])
        risk_score = max(risk_score, u_score) if payload_type == "url_qr" else min(98.0, risk_score + 0.65 * u_score)
        for uind in url_analysis.get("indicators", []):
            indicators.append({
                "indicator": f"[Decoded URL] {uind['indicator']}",
                "detail": uind["detail"],
                "severity": uind["severity"],
            })

    risk_score = round(min(98.0, risk_score), 1)
    if risk_score >= 75:
        risk_level = "CRITICAL"
    elif risk_score >= 50:
        risk_level = "HIGH"
    elif risk_score >= 25:
        risk_level = "MEDIUM"
    else:
        risk_level = "LOW"

    confidence = round(92.0 if (decoded_info["decoded_from_image"] and (upi_details or url_analysis)) else 84.0, 1)

    recommendations = [
        "CRITICAL REMINDER: You NEVER need to scan a QR code or enter a UPI PIN to RECEIVE money into your bank account.",
        "This scanner decoded the payload locally in read-only mode — no link was opened and no payment intent was launched.",
    ]
    if risk_score >= 45:
        recommendations.insert(0, "STOP: Do NOT scan this QR in any UPI app or visit the decoded destination URL.")
        recommendations.append("Report fraudulent UPI IDs or QR links via chakshu (sancharsaathi.gov.in) or cybercrime.gov.in / 1930.")
    else:
        recommendations.append("Before paying any QR, always confirm the merchant's verified registered name on the UPI confirmation screen.")

    return {
        "success": True,
        "payload_type": payload_type,
        "raw_payload": raw_payload,
        "decoded_info": decoded_info,
        "upi_details": upi_details,
        "url_analysis": url_analysis,
        "indicators": indicators,
        "risk_score": risk_score,
        "risk_level": risk_level,
        "detection_confidence": confidence,
        "security_notice": "Safe static inspection completed. No URL was navigated and no payment action was triggered.",
        "recommendations": recommendations,
        "explainable_ai": {
            "what_was_detected": f"QR / UPI {risk_level} Risk ({payload_type.replace('_', ' ')})",
            "indicators_count": len(indicators),
            "evidence_items": [
                {"source_modality": "qr_upi", "indicator": ind["indicator"], "detail": ind["detail"], "severity": ind["severity"]}
                for ind in indicators
            ],
            "highlighted_spans": [],
            "could_not_be_verified": [
                "Live NPCI account-holder KYC registry cannot be queried directly from this scanner; verify recipient name inside your bank app before confirming any genuine payment."
            ],
            "model_limitations": [
                "QR & UPI rule inspection uses deterministic URI parsing and domain heuristics rather than a SHAP ML classifier (`shap_supported: false`)."
            ],
            "confidence_vs_probability_note": (
                f"Detection Confidence ({confidence}%) reflects successful QR decoding and field extraction. "
                f"Risk Score ({risk_score}/100) reflects matched payment fraud / phishing indicators."
            ),
            "recommended_actions": recommendations,
            "shap_explanations": [url_analysis["shap_explanation"]] if (url_analysis and url_analysis.get("shap_explanation", {}).get("shap_supported")) else [],
        },
    }
