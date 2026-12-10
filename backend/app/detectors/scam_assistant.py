"""
TrustGuard AI Scam Assistant – Context-Aware Cybersecurity & Triage Engine.

Capabilities:
- Understands user questions about WhatsApp messages, internships, OTP requests,
  clicked suspicious links, financial fraud reporting, deepfake audio/video, QR/UPI safety,
  and family cyber protection.
- Extracts and scans any URL, UPI URI, or suspicious text explicitly submitted in the message
  using TRUSTGUARD AI's live detectors.
- Recommends exact TRUSTGUARD AI scanner pages and immediate protective steps (including
  1930 National Cyber Crime Helpline & cybercrime.gov.in for active financial fraud).
- Localizes guidance across all 7 supported languages (en, hi, te, ta, kn, ml, bn).
"""

from typing import Any, Dict, List, Optional
import re

from app.detectors.brand_guard import analyze_brand_impersonation
from app.detectors.phishing_detector import analyze_url
from app.detectors.qr_upi_scanner import analyze_qr_and_upi
from app.detectors.regional_ai_service import SUPPORTED_LANGUAGES
from app.detectors.scam_chat_detector import analyze_scam_conversation, extract_urls_from_text
from app.detectors.student_shield import analyze_student_opportunity
from app.services.localization_service import _translate_strings_batch


def run_scam_assistant(
    *,
    message: str,
    language: str = "en",
    history: Optional[List[Dict[str, str]]] = None,
) -> Dict[str, Any]:
    text = (message or "").strip()
    if len(text) < 2:
        return {"success": False, "error": "Please enter a question or paste a suspicious message/link."}

    lower = text.lower()
    recommended_scanners: List[Dict[str, str]] = []
    live_scans: List[Dict[str, Any]] = []
    action_steps: List[str] = []
    reply_parts: List[str] = []

    # 1. Detect explicit UPI URI or QR payment question
    upi_matches = re.findall(r"upi://pay\?[^\s]+", text, flags=re.IGNORECASE)
    if upi_matches:
        qr_res = analyze_qr_and_upi(payload_text=upi_matches[0])
        if qr_res.get("success"):
            live_scans.append({
                "module": "QR & UPI Scanner",
                "route": "/qr-upi",
                "risk_level": qr_res["risk_level"],
                "risk_score": qr_res["risk_score"],
                "summary": qr_res["explainable_ai"]["what_was_detected"],
            })
            reply_parts.append(
                f"I ran your UPI URI through the QR & UPI Security Scanner: Risk {qr_res['risk_level']} ({qr_res['risk_score']}/100). "
                + ("Never scan a QR or enter your UPI PIN to receive money or refunds." if qr_res["risk_score"] >= 30 else "No obvious lure words detected, still confirm the recipient name in your official UPI app.")
            )
        recommended_scanners.append({"label": "QR & UPI Scanner", "route": "/qr-upi"})

    # 2. Detect explicit URLs inside message
    urls = extract_urls_from_text(text)
    if urls:
        u_res = analyze_url(urls[0], check_network=True)
        b_res = analyze_brand_impersonation(url=urls[0], message_text=text)
        if u_res.get("success"):
            live_scans.append({
                "module": "Phishing URL Scanner",
                "route": "/phishing",
                "risk_level": u_res["risk_level"],
                "risk_score": u_res["risk_score"],
                "summary": f"{u_res['threat_category']} ({u_res['domain_info']['registered_domain']})",
            })
            reply_parts.append(
                f"Live URL check on `{u_res['domain_info']['registered_domain']}` returned {u_res['risk_level']} ({u_res['risk_score']}/100): {u_res['threat_category']}."
            )
        if b_res.get("success") and b_res.get("suspected_brand") != "No specific protected brand identified":
            recommended_scanners.append({"label": "BrandGuard AI", "route": "/brand-guard"})
        recommended_scanners.append({"label": "Phishing URL Scanner", "route": "/phishing"})

    # 3. Topic & Scenario Routing
    is_urgent_fraud = any(k in lower for k in ["otp", "clicked", "debited", "stolen", "hacked", "transferred money", "financial fraud", "lost money", "report fraud"])
    is_internship = any(k in lower for k in ["internship", "placement", "job offer", "scholarship", "registration fee", "recruiter", "admission"])
    is_whatsapp_or_msg = any(k in lower for k in ["whatsapp", "sms", "message", "kyc", "lottery", "bank account will be blocked", "digital arrest", "courier"])
    is_deepfake_voice = any(k in lower for k in ["deepfake", "voice", "audio", "cloned voice", "recording"])
    is_deepfake_media = any(k in lower for k in ["video", "image", "photo", "face swap"])
    is_qr_question = ("qr" in lower or "upi" in lower) and not upi_matches
    is_family = any(k in lower for k in ["family", "parents", "elderly", "mother", "father", "grandparents"])
    is_fact_check = any(k in lower for k in ["fake news", "fact check", "rumor", "claim", "true or false"])

    if is_internship:
        st_res = analyze_student_opportunity(category="Internships", text=text)
        if st_res.get("success"):
            live_scans.append({
                "module": "StudentShield AI",
                "route": "/student-shield",
                "risk_level": st_res["risk_level"],
                "risk_score": st_res["risk_score"],
                "summary": st_res["verdict"],
            })
            reply_parts.append(
                f"StudentShield AI check: {st_res['verdict']} (Risk {st_res['risk_level']}, {st_res['risk_score']}/100). "
                "Legitimate employers never ask students for registration fees, security deposits, or laptop kits before hiring."
            )
        recommended_scanners.append({"label": "StudentShield AI", "route": "/student-shield"})

    if (is_whatsapp_or_msg or len(text.split()) >= 10) and not is_internship and not live_scans:
        sc_res = analyze_scam_conversation(text)
        if sc_res.get("success") and sc_res["risk_score"] >= 26:
            live_scans.append({
                "module": "Scam Conversation Analyzer",
                "route": "/scam-chat",
                "risk_level": sc_res["risk_level"],
                "risk_score": sc_res["risk_score"],
                "summary": sc_res["scam_category"],
            })
            reply_parts.append(
                f"Scam Analyzer flagged this text as {sc_res['risk_level']} ({sc_res['risk_score']}/100) — {sc_res['scam_category']}."
            )
            recommended_scanners.append({"label": "Scam Chat Analyzer", "route": "/scam-chat"})

    if is_urgent_fraud:
        reply_parts.append(
            "URGENT CYBER TRIAGE: Never share any OTP, UPI PIN, CVV, or screen-sharing permission (AnyDesk/TeamViewer). "
            "If you clicked a suspect link or transferred money, immediately freeze your debit/credit card and UPI via your bank's official app or helpline, change passwords on a clean device, and report immediately."
        )
        action_steps.extend([
            "Dial the National Cyber Crime Helpline: 1930 (India) or file immediately at cybercrime.gov.in (time window within 1-2 hours maximizes fund freeze chances).",
            "Call your bank's official 24x7 fraud number from the back of your card to block cards/UPI.",
            "Preserve screenshots, UTR/transaction IDs, URLs, and caller numbers for your police/cyber complaint.",
        ])

    if is_deepfake_voice:
        reply_parts.append(
            "To check suspicious voice notes: notice robotic cadence, flat emotion, awkward breathing gaps, or urgent secrecy + money demands. "
            "Always hang up and call your relative/colleague back on their independently saved number — never trust caller ID or voice tone alone."
        )
        recommended_scanners.append({"label": "Deepfake Audio Detector", "route": "/deepfake-audio"})

    if is_deepfake_media:
        reply_parts.append(
            "Upload suspect photos to Deepfake Image Detector (Yunet face + ELA + 2D FFT) or video clips (.mp4/.mov/.webm) to Deepfake Video Analyzer to inspect frame anomalies and AV sync."
        )
        recommended_scanners.append({"label": "Deepfake Image Detector", "route": "/deepfake-image"})
        recommended_scanners.append({"label": "Deepfake Video Analyzer", "route": "/deepfake-video"})

    if is_qr_question:
        reply_parts.append(
            "Remember the golden UPI rule: scanning a QR code and entering your UPI PIN ONLY sends money OUT of your account — you never scan a QR to receive cashback, OLX payments, or refunds."
        )
        recommended_scanners.append({"label": "QR & UPI Scanner", "route": "/qr-upi"})

    if is_family:
        reply_parts.append(
            "Protect family members by enabling our simplified Family Safety Shield, establishing a private family verification code-word for emergency calls, disabling unknown screen-sharing apps, and reminding elders never to share OTPs."
        )
        recommended_scanners.append({"label": "Family Safety Shield", "route": "/family-safety"})

    if is_fact_check:
        reply_parts.append(
            "Use our AI Fact Checker to break down a claim into entities/dates and retrieve real evidence references, or Fake News Detector for sensational language scoring."
        )
        recommended_scanners.append({"label": "AI Fact Checker", "route": "/fact-checker"})

    if not reply_parts:
        reply_parts.append(
            "I am TrustGuard Assistant. Paste any suspicious WhatsApp message, URL, upi:// payment link, internship offer, or ask how to verify a caller, QR code, photo, or claim — I will scan submitted indicators and guide you to the right forensic tool."
        )
        recommended_scanners.append({"label": "Multimodal Threat Scanner", "route": "/scanner"})

    if not action_steps:
        action_steps = [
            "Verify unexpected requests via official apps or independently saved phone numbers.",
            "Report suspected cyber fraud promptly via cybercrime.gov.in or helpline 1930.",
        ]

    # Deduplicate recommended_scanners
    seen_routes = set()
    uniq_scanners = []
    for s in recommended_scanners:
        if s["route"] not in seen_routes:
            seen_routes.add(s["route"])
            uniq_scanners.append(s)

    english_reply = "\n\n".join(reply_parts)
    localized_reply = english_reply
    localized_actions = action_steps
    translation_status = "native_english"

    if language in SUPPORTED_LANGUAGES and language != "en":
        batch_inputs = [english_reply, *action_steps]
        translated_list, ok_cnt, total_cnt = _translate_strings_batch(batch_inputs, language)
        if ok_cnt > 0 and len(translated_list) == len(batch_inputs):
            localized_reply = translated_list[0]
            localized_actions = translated_list[1:]
            translation_status = f"translated_{language}"
        else:
            translation_status = "fallback_english_translation_unavailable"

    return {
        "success": True,
        "language": language,
        "translation_status": translation_status,
        "reply": localized_reply,
        "english_reply": english_reply,
        "live_scans": live_scans,
        "recommended_scanners": uniq_scanners[:4],
        "action_steps": localized_actions,
        "emergency_contacts": {
            "india_helpline": "1930",
            "portal": "https://cybercrime.gov.in",
            "telecom_chakshu": "https://sancharsaathi.gov.in/sfc/",
        },
        "disclaimer": "TrustGuard Assistant gives safety guidance and runs configured local detectors; for active financial theft, contact your bank and helpline 1930 immediately.",
    }
