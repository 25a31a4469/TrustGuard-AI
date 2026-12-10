"""
StudentShield AI – Student Fraud & Opportunity Verification Module.

Protects students from fake internships, placement scams, recruitment fee demands,
fraudulent scholarships, fake exam/admission portals, and sham online courses.

Categories:
Internships | Placements | Scholarships | Admissions | Government Jobs | Online Courses

Connects:
- Text / Offer Letter linguistic fraud detectors
- OCR & Document Forensics on uploaded offer letters/screenshots
- Phishing URL & Brand Impersonation analysis on recruitment links
"""

from typing import Any, Dict, List, Optional
import re

from app.detectors.document_verifier import analyze_document_image
from app.detectors.phishing_detector import analyze_url
from app.detectors.scam_chat_detector import extract_urls_from_text


STUDENT_CATEGORIES = [
    "Internships",
    "Placements",
    "Scholarships",
    "Admissions",
    "Government Jobs",
    "Online Courses",
]

STUDENT_SCAM_PATTERNS = [
    (r"\b(?:registration|security|laptop|kit|training|processing|verification|seat\s*booking)\s*(?:fee|charge|deposit|amount)\b", "Upfront registration / training fee demand (major student scam indicator)", 32),
    (r"\b(?:pay\s*(?:rs\.?|inr|₹)?\s*\d{2,5}\s*(?:refundable|to\s*confirm|immediately|now))\b", "Requests 'refundable' deposit before onboarding", 30),
    (r"\b(?:no\s+interview|direct\s+selection|guaranteed\s+placement|100%\s+job\s+guarantee)\b", "Promises guaranteed selection / zero-interview placement", 24),
    (r"\b(?:earn|stipend|salary)\s*(?:rs\.?|inr|₹)?\s*(?:[4-9]\d{4}|\d{2,3}k|\d\s*lakh)\s*(?:per\s*week|daily|work\s*from\s*home|part\s*time)\b", "Unrealistic stipend/salary relative to minimal requirements", 26),
    (r"\b(?:limited\s+seats|offer\s+expires\s+today|within\s+\d+\s+hours|last\s+chance|urgent\s+reply)\b", "Artificial countdown urgency forcing hurried payment", 20),
    (r"\b(?:telegram|whatsapp)\s*(?:only|hr|group|mentor)\b", "Conducts corporate hiring solely over Telegram/WhatsApp", 18),
]

FREE_EMAIL_DOMAINS = {"gmail.com", "yahoo.com", "hotmail.com", "outlook.com", "rediffmail.com", "proton.me"}
CORPORATE_NAME_HINTS = ["tcs", "infosys", "wipro", "google", "microsoft", "amazon", "flipkart", "accenture", "deloitte", "aicte", "ugc", "iit", "nit", "upsc", "ssc", "isro", "drdo"]


def analyze_student_opportunity(
    *,
    category: str = "Internships",
    text: Optional[str] = None,
    company_or_institution: Optional[str] = None,
    recruiter_email: Optional[str] = None,
    website_url: Optional[str] = None,
    image_bytes: Optional[bytes] = None,
    image_filename: Optional[str] = None,
) -> Dict[str, Any]:
    norm_cat = category if category in STUDENT_CATEGORIES else "Internships"
    combined_parts: List[str] = []
    if company_or_institution:
        combined_parts.append(f"Organization: {company_or_institution.strip()}")
    if recruiter_email:
        combined_parts.append(f"Recruiter Email: {recruiter_email.strip()}")
    if text:
        combined_parts.append(text.strip())

    doc_analysis: Optional[Dict[str, Any]] = None
    ocr_text = ""
    if image_bytes:
        doc_analysis = analyze_document_image(image_bytes, filename=image_filename or "offer_letter.png", doc_type="offer_letter")
        if doc_analysis.get("success"):
            ocr_text = doc_analysis.get("ocr", {}).get("text", "")
            if ocr_text:
                combined_parts.append(ocr_text)

    combined_text = "\n".join(combined_parts).strip()
    if not combined_text and not website_url:
        return {"success": False, "error": "Provide job/scholarship text, recruiter email, offer URL, or upload an offer letter image."}

    indicators: List[Dict[str, Any]] = []
    rule_score = 0.0

    for pattern, reason, weight in STUDENT_SCAM_PATTERNS:
        if re.search(pattern, combined_text, flags=re.IGNORECASE):
            rule_score += weight
            indicators.append({
                "indicator": reason,
                "detail": f"Detected matching pattern in {norm_cat.lower()} description/document.",
                "severity": "CRITICAL" if weight >= 30 else ("HIGH" if weight >= 22 else "MEDIUM"),
            })

    # Recruiter Email Authenticity Check
    email_domain = ""
    if recruiter_email and "@" in recruiter_email:
        email_domain = recruiter_email.strip().lower().split("@", 1)[1]
        comp_low = f"{company_or_institution or ''} {combined_text}".lower()
        if email_domain in FREE_EMAIL_DOMAINS:
            impersonated = [c for c in CORPORATE_NAME_HINTS if c in comp_low]
            if impersonated:
                rule_score += 28.0
                indicators.append({
                    "indicator": "Enterprise / Government organization using free consumer email",
                    "detail": f"Email domain '@{email_domain}' is a free webmail provider while referencing '{impersonated[0].upper()}'.",
                    "severity": "HIGH",
                })
            else:
                rule_score += 12.0
                indicators.append({
                    "indicator": "Unverified free webmail recruiter contact",
                    "detail": f"Sender uses '@{email_domain}' rather than a verified corporate or university domain.",
                    "severity": "MEDIUM",
                })

    # Website / Embedded URL checks
    urls_to_check: List[str] = []
    if website_url and website_url.strip():
        urls_to_check.append(website_url.strip())
    for u in extract_urls_from_text(combined_text):
        if u not in urls_to_check:
            urls_to_check.append(u)

    url_reports: List[Dict[str, Any]] = []
    max_url_risk = 0.0
    for u in urls_to_check[:3]:
        ures = analyze_url(u, check_network=True)
        if ures.get("success"):
            url_reports.append(ures)
            max_url_risk = max(max_url_risk, float(ures["risk_score"]))
            if ures["risk_score"] >= 35:
                for uind in ures.get("indicators", []):
                    indicators.append({
                        "indicator": f"[Portal URL] {uind['indicator']}",
                        "detail": uind["detail"],
                        "severity": uind["severity"],
                    })

    # Document / Offer Letter image tampering check
    if doc_analysis and doc_analysis.get("success") and doc_analysis["risk_score"] >= 35:
        for dind in doc_analysis.get("indicators", []):
            indicators.append({
                "indicator": f"[Offer Letter Forensics] {dind['indicator']}",
                "detail": dind["detail"],
                "severity": dind["severity"],
            })

    doc_risk = float(doc_analysis["risk_score"]) if (doc_analysis and doc_analysis.get("success")) else 0.0
    risk_score = round(min(98.0, max(rule_score, max_url_risk, doc_risk) + (10.0 if (rule_score >= 30 and (max_url_risk >= 40 or doc_risk >= 40)) else 0.0)), 1)

    if risk_score >= 75:
        risk_level = "CRITICAL"
        verdict = f"High-Risk {norm_cat} Scam Pattern"
    elif risk_score >= 50:
        risk_level = "HIGH"
        verdict = f"Likely Fraudulent {norm_cat} Offer"
    elif risk_score >= 25:
        risk_level = "MEDIUM"
        verdict = f"Unverified / Suspicious {norm_cat} Signals"
    else:
        risk_level = "LOW"
        verdict = f"No Strong Scam Signals Detected ({norm_cat})"

    checklist = [
        f"Legitimate companies and universities rarely charge 'registration', 'kit', or 'refundable security' fees for {norm_cat.lower()}.",
        "Verify the recruiter email domain against the company's official `.com` / `.ac.in` / `.gov.in` careers page.",
        "For Government Jobs & Scholarships in India, confirm notifications strictly on `.gov.in` / `.nic.in` portals (e.g., scholarships.gov.in, ssc.gov.in, upsc.gov.in).",
        "Cross-check internships on AICTE Internship Portal, your college Placement Cell, or official company career dashboards.",
    ]

    recs = [
        "Do NOT pay any registration fee, courier fee, or training deposit via UPI or QR code." if risk_score >= 40 else "Verify this opportunity directly through your college placement cell or the organization's official careers site.",
        "Never upload Aadhaar, PAN, or bank passbook photos to unverified Google Forms or `.xyz`/`.top` portals.",
    ]
    if risk_score >= 65:
        recs.append("Report recruitment fraud at cybercrime.gov.in or call 1930 if any payment was transferred.")

    confidence = round(min(92.0, 62.0 + len(indicators) * 6.5 + (8.0 if url_reports else 0.0) + (8.0 if doc_analysis else 0.0)), 1)

    return {
        "success": True,
        "category": norm_cat,
        "verdict": verdict,
        "risk_level": risk_level,
        "risk_score": risk_score,
        "detection_confidence": confidence,
        "recruiter_email_domain": email_domain or None,
        "urls_analyzed": url_reports,
        "document_forensics": doc_analysis,
        "indicators": indicators,
        "verification_checklist": checklist,
        "recommendations": recs,
        "explainable_ai": {
            "what_was_detected": verdict,
            "indicators_count": len(indicators),
            "evidence_items": [
                {"source_modality": "student_shield", "indicator": ind["indicator"], "detail": ind["detail"], "severity": ind["severity"]}
                for ind in indicators
            ],
            "highlighted_spans": [],
            "could_not_be_verified": [
                "Live corporate HR employment records and university registrar databases are private and cannot be queried externally."
            ],
            "model_limitations": [
                "Combines StudentShield rule patterns with deterministic URL & document checks; confirm genuine offers via official placement offices."
            ],
            "confidence_vs_probability_note": (
                f"Detection Confidence ({confidence}%) reflects available offer details (text, recruiter domain, URL, letter forensics). "
                f"Risk Score ({risk_score}/100) estimates fraud likelihood."
            ),
            "recommended_actions": recs,
            "shap_explanations": [u["shap_explanation"] for u in url_reports if u.get("shap_explanation", {}).get("shap_supported")],
        },
    }
