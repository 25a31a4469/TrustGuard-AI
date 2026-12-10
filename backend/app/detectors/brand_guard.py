"""
BrandGuard AI – Brand & Institution Impersonation Detector.

Analyzes URLs, screenshots (via OCR + structural heuristics), brand names, and suspicious
messages to detect domain spoofing, typosquatting, suspicious subdomains, and fake login lures.

Policy:
- Never claims a website is officially affiliated with a brand unless the host matches
  the documented official domain registry cleanly.
- Never renders untrusted remote HTML or auto-opens suspect sites.
"""

from typing import Any, Dict, List, Optional
from urllib.parse import urlparse
import tldextract

from app.detectors.ocr_service import extract_text_from_image_bytes
from app.detectors.phishing_detector import analyze_url, _levenshtein
from app.detectors.scam_chat_detector import extract_urls_from_text


OFFICIAL_BRAND_REGISTRY: Dict[str, List[str]] = {
    "State Bank of India (SBI)": ["onlinesbi.sbi", "sbi.co.in", "bank.sbi"],
    "HDFC Bank": ["hdfcbank.com"],
    "ICICI Bank": ["icicibank.com"],
    "Axis Bank": ["axisbank.com"],
    "Kotak Mahindra Bank": ["kotak.com"],
    "Paytm": ["paytm.com"],
    "PhonePe": ["phonepe.com"],
    "Google Pay / Google": ["google.com", "pay.google.com"],
    "NPCI / BHIM UPI": ["npci.org.in", "bhimupi.org.in"],
    "Income Tax India": ["incometax.gov.in", "incometaxindia.gov.in"],
    "UIDAI / Aadhaar": ["uidai.gov.in", "myaadhaar.uidai.gov.in"],
    "EPFO": ["epfindia.gov.in"],
    "DigiLocker": ["digilocker.gov.in"],
    "IRCTC": ["irctc.co.in"],
    "Amazon": ["amazon.in", "amazon.com"],
    "Flipkart": ["flipkart.com"],
    "TCS": ["tcs.com"],
    "Infosys": ["infosys.com"],
    "Microsoft": ["microsoft.com", "login.microsoftonline.com"],
    "WhatsApp": ["whatsapp.com", "web.whatsapp.com"],
    "PayPal": ["paypal.com"],
}

BRAND_ALIASES = {
    "sbi": "State Bank of India (SBI)",
    "onlinesbi": "State Bank of India (SBI)",
    "yono": "State Bank of India (SBI)",
    "hdfc": "HDFC Bank",
    "icici": "ICICI Bank",
    "axis": "Axis Bank",
    "kotak": "Kotak Mahindra Bank",
    "paytm": "Paytm",
    "phonepe": "PhonePe",
    "gpay": "Google Pay / Google",
    "googlepay": "Google Pay / Google",
    "google": "Google Pay / Google",
    "npci": "NPCI / BHIM UPI",
    "bhim": "NPCI / BHIM UPI",
    "incometax": "Income Tax India",
    "uidai": "UIDAI / Aadhaar",
    "aadhaar": "UIDAI / Aadhaar",
    "epfo": "EPFO",
    "epfindia": "EPFO",
    "digilocker": "DigiLocker",
    "irctc": "IRCTC",
    "amazon": "Amazon",
    "flipkart": "Flipkart",
    "tcs": "TCS",
    "infosys": "Infosys",
    "microsoft": "Microsoft",
    "whatsapp": "WhatsApp",
    "paypal": "PayPal",
}


def analyze_brand_impersonation(
    *,
    url: Optional[str] = None,
    brand_name: Optional[str] = None,
    message_text: Optional[str] = None,
    image_bytes: Optional[bytes] = None,
    image_filename: Optional[str] = None,
) -> Dict[str, Any]:
    ocr_text = ""
    if image_bytes:
        ocr_res = extract_text_from_image_bytes(image_bytes, filename=image_filename or "brand_screenshot.png")
        ocr_text = ocr_res.get("text", "") if isinstance(ocr_res, dict) else ""

    combined_text = " ".join(p for p in [brand_name or "", message_text or "", ocr_text] if p).strip()
    candidate_urls: List[str] = []
    if url and url.strip():
        candidate_urls.append(url.strip())
    for u in extract_urls_from_text(combined_text):
        if u not in candidate_urls:
            candidate_urls.append(u)

    if not candidate_urls and not combined_text:
        return {"success": False, "error": "Provide a URL, brand name, message, or screenshot to check for brand impersonation."}

    url_analysis = analyze_url(candidate_urls[0], check_network=True) if candidate_urls else None
    indicators: List[Dict[str, Any]] = []
    suspected_brand: Optional[str] = None
    official_domains: List[str] = []
    affiliation_verified = False
    risk_score = 0.0

    # Identify brand mentioned explicitly or inside URL/OCR text
    searchable = f"{brand_name or ''} {candidate_urls[0] if candidate_urls else ''} {combined_text}".lower()
    for alias, canonical in BRAND_ALIASES.items():
        if alias in searchable:
            suspected_brand = canonical
            official_domains = OFFICIAL_BRAND_REGISTRY[canonical]
            break

    if url_analysis and url_analysis.get("success"):
        reg_dom = url_analysis["domain_info"]["registered_domain"].lower()
        hostname = url_analysis["domain_info"]["hostname"].lower()
        risk_score = float(url_analysis["risk_score"])

        if suspected_brand and official_domains:
            if reg_dom in official_domains or any(reg_dom.endswith("." + od) for od in official_domains):
                affiliation_verified = True
                risk_score = min(risk_score, 12.0)
                indicators.append({
                    "indicator": "Domain matches verified official brand registry",
                    "detail": f"Registered domain '{reg_dom}' belongs to {suspected_brand} official domain list ({', '.join(official_domains)}).",
                    "severity": "LOW",
                })
            else:
                affiliation_verified = False
                # Compute edit distance vs official SLD
                ext = tldextract.extract(hostname)
                sld = ext.domain.lower()
                min_dist = min((_levenshtein(sld, od.split(".")[0]) for od in official_domains), default=99)
                if min_dist <= 2:
                    risk_score = max(risk_score, 84.0)
                    indicators.append({
                        "indicator": "Lookalike typosquatted domain against official brand",
                        "detail": f"Domain '{reg_dom}' is within {min_dist} edit(s) of {suspected_brand}'s official domain ({official_domains[0]}).",
                        "severity": "CRITICAL",
                    })
                else:
                    risk_score = max(risk_score, 74.0)
                    indicators.append({
                        "indicator": "Unofficial domain impersonating protected brand",
                        "detail": f"Mentions or mimics '{suspected_brand}' while hosted on unrelated domain '{reg_dom}' (official: {', '.join(official_domains)}).",
                        "severity": "CRITICAL",
                    })

        for uind in url_analysis.get("indicators", []):
            indicators.append({
                "indicator": uind["indicator"],
                "detail": uind["detail"],
                "severity": uind["severity"],
            })

    elif combined_text:
        # Message/screenshot only without link
        if suspected_brand:
            if any(term in searchable for term in ["otp", "kyc", "blocked", "suspended", "urgent", "refund", "verify", "click"]):
                risk_score = 58.0
                indicators.append({
                    "indicator": f"Credential/urgency request referencing {suspected_brand}",
                    "detail": f"Text claims urgent account/KYC action for {suspected_brand} without providing an official verifiable `.gov`/bank portal.",
                    "severity": "HIGH",
                })
            else:
                risk_score = 22.0
                indicators.append({
                    "indicator": f"References {suspected_brand} without verifiable domain URL",
                    "detail": "No clickable domain was found in the snippet; cannot verify brand authenticity from text/screenshot alone.",
                    "severity": "MEDIUM",
                })

    if image_bytes and not ocr_text:
        indicators.append({
            "indicator": "Visual logo matching unavailable",
            "detail": "No readable text/URL could be extracted via OCR; BrandGuard AI does not guess logo authenticity without visual CNN matching.",
            "severity": "LOW",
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

    confidence = round(90.0 if url_analysis else 66.0, 1)
    recs = [
        f"Always access {suspected_brand or 'your bank or portal'} exclusively via its verified official domain ({', '.join(official_domains) if official_domains else 'official app/website'})."
    ]
    if not affiliation_verified and risk_score >= 40:
        recs.insert(0, "WARNING: This URL/message is NOT confirmed as officially affiliated. Do NOT enter passwords, PINs, or OTPs.")

    return {
        "success": True,
        "suspected_brand": suspected_brand or "No specific protected brand identified",
        "official_domains": official_domains,
        "affiliation_verified": affiliation_verified,
        "analyzed_url": candidate_urls[0] if candidate_urls else None,
        "url_analysis": url_analysis,
        "ocr_extracted_text": ocr_text[:1000] if ocr_text else None,
        "indicators": indicators,
        "risk_score": risk_score,
        "risk_level": risk_level,
        "detection_confidence": confidence,
        "verification_sources": ["TrustGuard Official Domain Registry (NPCI, RBI-regulated Banks, Gov.in Portals)"] + (
            [f"Passive TLS Check ({url_analysis['domain_info'].get('tls_issuer')})"] if (url_analysis and url_analysis.get("domain_info", {}).get("tls_issuer")) else []
        ),
        "recommendations": recs,
        "explainable_ai": {
            "what_was_detected": (
                f"Verified Official Domain ({suspected_brand})" if affiliation_verified
                else f"Potential Impersonation of {suspected_brand}" if (suspected_brand and risk_score >= 45)
                else "Brand / Domain Inspection Result"
            ),
            "indicators_count": len(indicators),
            "evidence_items": [
                {"source_modality": "brand_guard", "indicator": ind["indicator"], "detail": ind["detail"], "severity": ind["severity"]}
                for ind in indicators
            ],
            "highlighted_spans": [],
            "could_not_be_verified": [
                "Brand trademark visual logo embeddings are not computed unless a domain/OCR match is present."
            ],
            "model_limitations": [
                "Protected brand coverage depends on our curated official Indian/global institution registry."
            ],
            "confidence_vs_probability_note": (
                f"Detection Confidence ({confidence}%) reflects domain/text coverage; Risk Score ({risk_score}/100) estimates spoofing risk."
            ),
            "recommended_actions": recs,
            "shap_explanations": [url_analysis["shap_explanation"]] if (url_analysis and url_analysis.get("shap_explanation", {}).get("shap_supported")) else [],
        },
    }
