"""
AI Scam Conversation Analyzer.

Analyzes pasted chats or OCR-extracted WhatsApp/SMS screenshots line-by-line.
Detects OTP harvesting, emergency money requests, fake job offers, lottery scams,
bank impersonation, government/digital arrest fraud, urgency manipulation, and URLs.
"""

from typing import Any, Dict, List
import re

from app.services.ml_trainer import model_registry


SCAM_RULES = [
    ("otp_harvesting", r"\b(otp|one\s*time\s*password|cvv|pin|6[\s-]*digit\s*code|share\s*code)\b", "OTP / credential harvesting attempt", 32),
    ("urgency_pressure", r"\b(immediately|urgent|today|within\s*\d+\s*(min|minute|hour)|last\s*chance|blocked\s*today|suspended|expire)\b", "Urgency / panic-based pressure", 20),
    ("bank_impersonation", r"\b(sbi|hdfc|icici|axis|yono|kyc|pan\s*card|bank\s*account|netbanking|debit\s*card|account\s*freeze)\b", "Possible bank / KYC impersonation", 26),
    ("upi_payment_lure", r"\b(upi|scan\s*qr|qr\s*code|paytm|phonepe|gpay|google\s*pay|enter\s*pin\s*to\s*receive|collect\s*request|cashback)\b", "Suspicious UPI / payment lure", 28),
    ("digital_arrest", r"\b(cbi|ncb|cyber\s*cell|mumbai\s*police|trai|customs|parcel\s*seized|digital\s*arrest|money\s*laundering|warrant|skype)\b", "Government / Law-enforcement ('Digital Arrest') impersonation", 36),
    ("job_scam", r"\b(work\s*from\s*home|part[\s-]*time\s*job|like\s*youtube|telegram\s*task|daily\s*income|registration\s*fee|refundable\s*deposit)\b", "Fake job / prepaid task scam pattern", 28),
    ("lottery_scam", r"\b(won|winner|lottery|kbc|lucky\s*draw|lakh|crore|processing\s*fee|claim\s*prize)\b", "Lottery / prize advance-fee scam", 30),
    ("emergency_money", r"\b(accident|hospital|lost\s*my\s*phone|new\s*number|send\s*money|transfer\s*now|deep\s*trouble|bail)\b", "Emergency money / identity impersonation cue", 24),
    ("external_link", r"(https?://\S+|www\.\S+|\b[a-z0-9-]+\.(?:xyz|top|click|tk|ml|info|com|in)/\S*)", "Suspicious external link embedded in chat", 18),
]

CATEGORY_LABELS = {
    "bank_impersonation": "Bank / KYC Impersonation",
    "otp_harvesting": "OTP & Credential Harvesting",
    "upi_scam": "UPI / QR Payment Fraud",
    "job_scam": "Fake Job / Task Scam",
    "lottery_scam": "Lottery / Prize Advance-Fee Scam",
    "digital_arrest": "Digital Arrest / Official Impersonation",
    "family_emergency": "Emergency Identity Impersonation",
    "benign": "No Strong Scam Indicators",
}


def extract_urls_from_text(text: str) -> List[str]:
    found = re.findall(r"https?://[^\s<>\"']+|www\.[^\s<>\"']+", text or "", flags=re.IGNORECASE)
    seen = []
    for u in found:
        clean = u.rstrip(".,;:!?)")
        if clean not in seen:
            seen.append(clean)
    return seen


def analyze_scam_conversation(text: str) -> Dict[str, Any]:
    cleaned = (text or "").strip()
    if len(cleaned) < 5:
        return {
            "success": False,
            "error": "Please paste a conversation or upload a chat screenshot containing readable text.",
        }

    model_registry.ensure_models_loaded()
    proba = model_registry.scam_text_pipeline.predict_proba([cleaned])[0]
    classes = list(model_registry.scam_text_pipeline.classes_)
    class_probs = {cls: float(p) for cls, p in zip(classes, proba)}
    benign_prob = class_probs.get("benign", 0.0)
    ml_scam_prob = 1.0 - benign_prob
    top_ml_cls = max((c for c in classes if c != "benign"), key=lambda c: class_probs.get(c, 0.0))

    lines = [ln.strip() for ln in cleaned.splitlines() if ln.strip()]
    if len(lines) == 1 and len(cleaned) > 120:
        # Split long single-line pasted messages by sentence for granular highlighting
        lines = [s.strip() for s in re.split(r"(?<=[.!?])\s+", cleaned) if s.strip()]

    analyzed_messages: List[Dict[str, Any]] = []
    detected_categories: Dict[str, int] = {}
    suspicious_phrases: List[str] = []
    indicator_list: List[Dict[str, Any]] = []
    seen_indicators = set()
    max_line_score = 0.0

    for idx, line in enumerate(lines, start=1):
        line_score = 0.0
        line_tags: List[str] = []
        line_matches: List[str] = []

        for cat, pattern, label, weight in SCAM_RULES:
            matches = re.findall(pattern, line, flags=re.IGNORECASE)
            if matches:
                line_score += weight
                line_tags.append(label)
                detected_categories[cat] = detected_categories.get(cat, 0) + 1
                for m in matches:
                    phrase = m if isinstance(m, str) else " ".join(x for x in m if x)
                    phrase = phrase.strip()
                    if phrase and phrase.lower() not in [sp.lower() for sp in suspicious_phrases]:
                        suspicious_phrases.append(phrase)
                    if phrase:
                        line_matches.append(phrase)
                if label not in seen_indicators:
                    seen_indicators.add(label)
                    indicator_list.append({
                        "indicator": label,
                        "category": cat,
                        "detail": f"Triggered on message #{idx}: \"{line[:100]}{'...' if len(line)>100 else ''}\"",
                        "weight": weight,
                    })

        max_line_score = max(max_line_score, line_score)
        msg_risk = "suspicious" if line_score >= 30 else ("caution" if line_score > 0 else "safe")
        analyzed_messages.append({
            "index": idx,
            "text": line,
            "status": msg_risk,
            "score": round(min(98.0, line_score), 1),
            "tags": line_tags,
            "matched_phrases": list(dict.fromkeys(line_matches)),
        })

    # Combine ML scam probability + deterministic rule matches
    total_rule_score = min(65.0, sum(i["weight"] for i in indicator_list) * 0.65)
    risk_score = min(98.0, (ml_scam_prob * 42.0) + total_rule_score)
    if len(indicator_list) >= 3:
        risk_score = max(risk_score, 76.0)
    elif len(indicator_list) == 0:
        risk_score = min(risk_score, 26.0)

    if risk_score >= 75:
        risk_level = "CRITICAL"
    elif risk_score >= 50:
        risk_level = "HIGH"
    elif risk_score >= 28:
        risk_level = "MEDIUM"
    else:
        risk_level = "LOW"

    # Determine primary scam category
    if indicator_list:
        dominant_rule_cat = max(detected_categories.items(), key=lambda kv: kv[1])[0]
        scam_category = CATEGORY_LABELS.get(dominant_rule_cat, top_ml_cls.replace("_", " ").title())
    elif ml_scam_prob >= 0.60:
        scam_category = CATEGORY_LABELS.get(top_ml_cls, "Potential Social Engineering")
    else:
        scam_category = "No Strong Scam Indicators"

    embedded_urls = extract_urls_from_text(cleaned)
    confidence = min(93.0, 56.0 + (len(indicator_list) * 9.0) + (10.0 if len(cleaned) > 40 else 4.0))

    recommendations = []
    if risk_score >= 28:
        recommendations.extend([
            "Never share OTPs, UPI PINs, CVV numbers, or screen-sharing access (AnyDesk/TeamViewer) with anyone.",
            "Remember: Receiving money via UPI NEVER requires entering your UPI PIN or scanning a QR code.",
            "Do not click links inside unsolicited SMS/WhatsApp messages; verify directly on the official app or helpline.",
            "If threatened with 'Digital Arrest' or police action on video call, hang up immediately and report at cybercrime.gov.in or 1930.",
        ])
    else:
        recommendations.append("No high-risk scam patterns found, though you should still avoid sharing sensitive personal details with unverified contacts.")

    return {
        "success": True,
        "scam_category": scam_category,
        "risk_score": round(risk_score, 1),
        "risk_level": risk_level,
        "detection_confidence": round(confidence, 1),
        "ml_scam_probability": round(ml_scam_prob * 100, 1),
        "messages": analyzed_messages,
        "suspicious_phrases": suspicious_phrases[:15],
        "indicators": indicator_list,
        "embedded_urls": embedded_urls,
        "explanation": (
            f"Analyzed {len(analyzed_messages)} conversation segment(s). Detected {len(indicator_list)} scam indicator(s) "
            f"with baseline text-intent risk {ml_scam_prob*100:.0f}%. Category: {scam_category}."
        ),
        "recommended_action": recommendations[0],
        "recommendations": recommendations,
        "limitations": [
            "Pattern and NLP classification flags known social-engineering tactics; polite or novel scams without urgency cues may score lower.",
            "Always verify unexpected payment or identity claims through an independent trusted channel.",
        ],
    }
