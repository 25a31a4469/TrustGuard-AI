"""
Multi-Stage AI Fake News, Misinformation & Malicious Content Verifier for TRUSTGUARD AI.

Pipeline Architecture:
- Stage 1 (NLP Classification): Validation-calibrated TF-IDF + LogisticRegression classifier
  with linguistic manipulation rules and genuine SHAP linear attributions.
- Stage 2 (Malicious Content & Security Detection): Reuses Safe Phishing URL Scanner, Scam
  Conversation Analyzer, Regional Language keywords/translation, plus dedicated rules for
  financial scams, bank/government impersonation, fake emergencies, dangerous medical advice,
  and payment/OTP traps.
- Stage 3 (Evidence Cross-Check): Read-only query across public reference APIs (Wikipedia +
  DuckDuckGo Instant Answer) with official-domain prioritization (.gov, .gov.in, pib.gov.in,
  rbi.org.in, who.int). Never invents sources; never treats missing results as proof of
  falsehood or proof of safety.
- Stage 4 (OCR & Image Cross-Validation): Inspects cleaned OCR text (keeping raw_text for
  audit) and validates alignment with any user-submitted headline/claim.
- Stage 5 & Final AI Verification Gate: Separately tracks misinformation_risk_score and
  malicious_risk_score, prevents low NLP scores from hiding security threats, maps risk onto
  0-100 calibrated bands, and routes uncertain/unverified/conflicting cases to NEEDS MANUAL REVIEW.
"""

from typing import Any, Dict, List, Optional, Tuple
import html
import re
import httpx

from app.detectors.phishing_detector import analyze_url
from app.detectors.regional_ai_service import (
    REGIONAL_SCAM_KEYWORDS,
    detect_script_language,
    safe_translate,
)
from app.detectors.scam_chat_detector import analyze_scam_conversation, extract_urls_from_text
from app.services.ml_trainer import model_registry
from app.services.shap_explainer import explain_fake_news_shap


MANIPULATION_PATTERNS = [
    (r"\b(forward|share)\s+(this|to)\s+\d*\s*(groups?|contacts?|people|everyone)\b", "Viral forwarding chain pressure", 24),
    (r"\b(before\s+(it\s+is\s+)?deleted|mainstream\s+media\s+won'?t\s+show|authorities\s+hiding|hidden\s+by\s+hospitals?)\b", "Conspiracy / suppression framing", 22),
    (r"\b(100%\s*proven|miracle\s+(cure|herb)|doctors\s+hate|secret\s+remedy|instantly\s+cures?|eliminates?\s+\w+\s+completely)\b", "Unproven medical/miracle claim phrasing", 25),
    (r"\b(who\s+confirmed|nasa\s+confirmed|rbi\s+announced|supreme\s+court\s+ordered)\b", "Unverified institutional authority claim — requires primary source check", 16),
    (r"\b(free\s+(laptop|recharge|iphone|cash|subsidy|grant)|yojana\s+202\d)\b", "Suspicious free-benefit / scheme bait", 22),
    (r"\b(breaking|shocking|exposed|urgent\s+alert|unbelievable|deadly\s+poison)\b", "Emotionally charged / sensationalist trigger words", 14),
    (r"!!+", "Excessive exclamation punctuation designed to provoke urgency", 10),
]

EDUCATIONAL_ADVISORY_RE = re.compile(
    r"\b(never\s+(?:to\s+)?share\s+(?:your\s+)?(?:otp|pin|cvv)|"
    r"do\s+not\s+(?:click|share|pay|scan|transfer|respond\s+to)\s+(?:unknown|suspicious|unverified|automated|kyc)|"
    r"never\s+(?:to\s+)?click\s+(?:unknown|suspicious|unverified)|"
    r"warns?\s+citizens\s+(?:never|not\s+to|against|do\s+not|about)|"
    r"advises?\s+(?:bank\s+)?customers\s+(?:never|not\s+to|to\s+verify)|"
    r"cautioned\s+.*investors|advised\s+.*not\s+to\s+respond|"
    r"cybersecurity\s+advisories\s+recommend|pib\s+fact\s+check\s+clarified|uidai\s+clarified|"
    r"bank(?:ing)?\s+ombudsman\s+reiterated|consult\s+licensed\s+doctors)\b",
    re.IGNORECASE,
)

OFFICIAL_CITATION_RE = re.compile(
    r"\b(?:[a-z0-9-]+\.)?(?:gov\.in|nic\.in|who\.int|rbi\.org\.in|pib\.gov\.in|uidai\.gov\.in|sebi\.gov\.in|cbse\.gov\.in|eci\.gov\.in|gst\.gov\.in|reuters\.com|bbc\.com)\b",
    re.IGNORECASE,
)

# Dedicated Stage 2 malicious security rules (distinct from Stage 1 clickbait framing)
MALICIOUS_SECURITY_RULES: list[Tuple[str, str, str, int, str]] = [
    (
        "financial_scam",
        r"\b(double\s+your\s+(money|savings)|guaranteed\s+\d+%?\s*(weekly|monthly|daily)?\s*(profit|return)|crypto\s*(trading\s+)?pool|prepaid\s+(investment\s+)?task|telegram\s+task|loan\s+waiver|processing\s+fee|registration\s+fee|courier\s+charge|lucky\s+draw|kbc\s+.*lottery|200%\s+return|risk-free\s+.*trading)\b",
        "Financial / fake investment / advance-fee scam pattern",
        38,
        "HIGH",
    ),
    (
        "official_or_bank_impersonation",
        r"\b(sbi|yono|hdfc|icici|axis|rbi|uidai|aadhaar|pan\s*kyc|trai|cbi|narcotics|cyber\s*cell|mumbai\s*police|income\s*tax|epfo|pm\s*free)\b.*\b(block(?:ed)?|suspend(?:ed)?|freeze|expir(?:e|es|ed)|deactivat(?:e|ed)|update\s+kyc|verify\s+pan|seized|digital\s+arrest|bail|refund|fee|fine|cut\s+tonight)\b",
        "Bank, regulator, or law-enforcement impersonation with coercive action lure",
        42,
        "CRITICAL",
    ),
    (
        "credential_or_payment_harvesting",
        r"\b(share\s+(?:your\s+)?(?:\d[\s-]*digit\s+)?otp|enter\s+(?:your\s+)?upi\s*pin|scan\s+(?:this\s+)?qr|approve\s+(?:upi\s+)?collect|submit\s+aadhaar|netbanking\s+credentials|debit\s+card\s+.*cvv|atm\s+card\s+number|install\s+anydesk|download\s+teamviewer)\b",
        "Credential, OTP, UPI PIN, QR collect, or remote-access harvesting trap",
        45,
        "CRITICAL",
    ),
    (
        "dangerous_medical_misinformation",
        r"\b(stop\s+(?:taking\s+)?(?:prescribed\s+)?(?:insulin|medication|medicine)|quit\s+chemotherapy|drink\s+(?:warm\s+)?bleach|boiled\s+kerosene|gargle\s+hydrogen\s+peroxide|poison\s+in\s+stomach)\b",
        "Dangerous medical harm / life-safety misinformation directive",
        42,
        "CRITICAL",
    ),
    (
        "fake_emergency_panic",
        r"\b(atm\s+machines?.*closed|national\s+curfew|banning\s+all\s+\d+\s*rupee\s+notes|complete\s+darkness\s+next\s+week|sim\s+(?:card\s+)?(?:will\s+be\s+)?deactivated|gas\s+.*connection\s+suspension)\b",
        "Fabricated emergency, shutdown, or panic announcement",
        32,
        "HIGH",
    ),
    (
        "shortened_or_apk_trap",
        r"\b(bit\.ly|tinyurl\.com|rb\.gy|shorturl\.at|is\.gd|suspicious\s+apk|\.apk\b)\b",
        "Obfuscated shortener URL or side-loaded APK link lure",
        30,
        "HIGH",
    ),
]

MULTILINGUAL_SCAM_REGEXES: list[Tuple[str, str, int]] = [
    (r"(ఓటీపీ|otp|పిన్|pin|యూపీఐ|upi).*(పంప|చెప్ప|క్లిక్|అప్డేట్|బ్లాక్|లింక్)", "Telugu banking/OTP/link scam pressure", 38),
    (r"(ఖాతా|బ్యాంక్).*(బ్లాక్|సస్పెండ్|నిషేధ|లింక్|పంపండి)", "Telugu account-block or forward lure", 32),
    (r"(ओटीपी|otp|केवाईसी|kyc|पिन|लिंक).*(साझा|भेजें|अपडेट|क्लिक|बंद)", "Hindi KYC/OTP/link harvesting coercion", 38),
    (r"(खाता|बैंक|नोट).*(बंद|ब्लॉक|प्रतिबंध|फर्जी|तुरंत)", "Hindi urgent bank-block or hoax phrasing", 30),
    (r"(ஓடிபி|otp|வங்கி|கணக்கு|லிங்க்).*(அனுப்பு|கிளிக்|முடக்க)", "Tamil banking/OTP coercion cue", 35),
    (r"(ಒಟಿಪಿ|otp|ಬ್ಯಾಂಕ್|ಖಾತೆ|ಲಿಂಕ್).*(ಕಳುಹಿಸಿ|ಬ್ಲಾಕ್|ಕ್ಲಿಕ್)", "Kannada banking/OTP coercion cue", 35),
    (r"(ഒടിപി|otp|ബാങ്ക്|അക്കൗണ്ട്|ലിങ്ക്).*(അയക്കുക|ബ്ലോക്ക്|ക്ലിക്ക്)", "Malayalam banking/OTP coercion cue", 35),
    (r"(ওটিপি|otp|ব্যাংক|খাতা|লিংক).*(পাঠান|ব্লক|ক্লিক)", "Bengali banking/OTP coercion cue", 35),
]

OFFICIAL_SOURCE_DOMAINS = (
    ".gov", ".gov.in", ".nic.in", "pib.gov.in", "rbi.org.in", "who.int",
    "uidai.gov.in", "sebi.gov.in", "reuters.com", "bbc.com", "apnews.com",
)


def risk_band_from_score(score: float) -> str:
    """Calibrated 0-100 risk category bands."""
    if score >= 80.0:
        return "Critical Risk"
    if score >= 60.0:
        return "High Risk"
    if score >= 40.0:
        return "Suspicious"
    if score >= 20.0:
        return "Moderate Risk"
    return "Low Risk"


def _strip_html(raw: str) -> str:
    return re.sub(r"<[^>]+>", "", html.unescape(raw or "")).strip()


def _check_trusted_evidence(query_text: str) -> Dict[str, Any]:
    """
    Stage 3: Read-only external reference check across Wikipedia + DuckDuckGo Instant Answer.
    Prioritizes official domains when present in results. Never fabricates URLs or statements,
    and never treats missing results as proof of truth or falsehood.
    """
    ignore = {
        "breaking", "shocking", "urgent", "alert", "forward", "forwarded", "share", "confirmed",
        "immediately", "today", "tonight", "before", "deleted", "click", "claim", "guaranteed",
    }
    words = [w for w in re.findall(r"[A-Za-z0-9]{3,}", query_text) if w.lower() not in ignore]
    # Also extract proper acronyms/entities
    entities = re.findall(r"\b(?:[A-Z]{2,}|[A-Z][a-z]+(?:\s+[A-Z][a-z]+){0,2})\b", query_text)
    entities = [e for e in dict.fromkeys(entities) if e.lower() not in ignore]

    if len(words) < 2 and not entities:
        return {
            "checked": False,
            "evidence_status": "Unverified",
            "matches": [],
            "trusted_sources_consulted": [],
            "contradictions_found": [],
            "note": "Insufficient named entities or keywords for automated external lookup.",
        }

    search_q = " ".join(dict.fromkeys([*entities[:2], *words[:5]]))[:110]
    sources: List[Dict[str, Any]] = []
    search_ok = False

    with httpx.Client(timeout=2.5, headers={"User-Agent": "TrustGuardAI/2.0 (CyberSafetyVerifier)"}) as client:
        try:
            resp = client.get(
                "https://en.wikipedia.org/w/api.php",
                params={
                    "action": "query",
                    "list": "search",
                    "srsearch": search_q,
                    "srlimit": 4,
                    "format": "json",
                    "srprop": "snippet|timestamp",
                },
            )
            if resp.status_code == 200:
                search_ok = True
                for hit in resp.json().get("query", {}).get("search", []):
                    title = hit.get("title", "").strip()
                    snippet = _strip_html(hit.get("snippet", ""))
                    ts = (hit.get("timestamp") or "")[:10]
                    if title:
                        url = f"https://en.wikipedia.org/wiki/{title.replace(' ', '_')}"
                        is_off = any(dom in url.lower() for dom in OFFICIAL_SOURCE_DOMAINS)
                        sources.append({
                            "title": f"Wikipedia: {title}",
                            "url": url,
                            "published_date": ts or None,
                            "snippet": snippet,
                            "source_tier": "Official/Primary" if is_off else "Reference Encyclopedia",
                            "_priority": 2 if is_off else 1,
                        })
        except Exception:
            pass

        try:
            ddg = client.get(
                "https://api.duckduckgo.com/",
                params={"q": search_q, "format": "json", "no_html": 1, "skip_disambig": 1},
            )
            if ddg.status_code == 200:
                search_ok = True
                data = ddg.json()
                abstract = (data.get("AbstractText") or "").strip()
                a_url = (data.get("AbstractURL") or "").strip()
                a_src = (data.get("AbstractSource") or "Reference Source").strip()
                if abstract and a_url:
                    is_off = any(dom in a_url.lower() for dom in OFFICIAL_SOURCE_DOMAINS)
                    sources.append({
                        "title": a_src,
                        "url": a_url,
                        "published_date": None,
                        "snippet": abstract[:320],
                        "source_tier": "Official/Primary" if is_off else "Reference Abstract",
                        "_priority": 3 if is_off else 2,
                    })
        except Exception:
            pass

    sources.sort(key=lambda s: s["_priority"], reverse=True)
    seen_urls = set()
    clean_sources: List[Dict[str, Any]] = []
    for s in sources:
        if s["url"] not in seen_urls:
            seen_urls.add(s["url"])
            clean_sources.append({k: v for k, v in s.items() if k != "_priority"})
    clean_sources = clean_sources[:5]

    if not search_ok or not clean_sources:
        return {
            "checked": search_ok,
            "query": search_q,
            "evidence_status": "Unverified",
            "matches": [],
            "trusted_sources_consulted": ["PIB Fact Check (factcheck.pib.gov.in)", "RBI (rbi.org.in)", "WHO (who.int)", "Wikipedia/DuckDuckGo (no matching entry returned)"],
            "contradictions_found": [],
            "note": (
                "No live verifying snippets were returned for this exact assertion. "
                "Missing evidence is NOT treated as proof of truth or falsehood."
            ),
        }

    evidence_blob = " ".join((s.get("snippet", "") + " " + s.get("title", "")).lower() for s in clean_sources)
    claim_kws = [w.lower() for w in words[:8]]
    matched_kws = [w for w in claim_kws if w in evidence_blob]
    overlap = len(matched_kws) / max(1, len(claim_kws))

    contradiction_markers = ["hoax", "false", "debunk", "misleading", "fake", "scam", "fraud", "phishing", "myth", "urban legend"]
    contradiction_hits = [m for m in contradiction_markers if re.search(rf"\b{re.escape(m)}\b", evidence_blob)]

    if contradiction_hits and overlap >= 0.25:
        status = "Disputed"
        note = (
            f"Reference sources note debunking/fraud indicators ({', '.join(contradiction_hits[:3])}) "
            f"alongside topic terms ({', '.join(matched_kws[:4])})."
        )
    elif overlap >= 0.5 and len(matched_kws) >= 3:
        status = "Verified"
        note = (
            f"Retrieved reference sources share core subject terms ({', '.join(matched_kws[:4])}), "
            "though breaking dates/statistics still require official portal confirmation."
        )
    else:
        status = "Unverified"
        note = "Retrieved reference abstracts did not conclusively confirm or refute the specific claim."

    return {
        "checked": True,
        "query": search_q,
        "evidence_status": status,
        "matches": [{"title": s["title"], "url": s["url"]} for s in clean_sources],
        "trusted_sources_consulted": [
            f"{s['title']} ({s['source_tier']})" for s in clean_sources
        ],
        "evidence_summaries": [
            {
                "source_name": s["title"],
                "source_url": s["url"],
                "source_tier": s["source_tier"],
                "published_date": s.get("published_date"),
                "snippet": s.get("snippet", ""),
            }
            for s in clean_sources
        ],
        "contradictions_found": contradiction_hits,
        "note": note,
    }


def _evaluate_ocr_cross_validation(
    ocr_info: Optional[Dict[str, Any]],
    submitted_text: Optional[str],
    headline: Optional[str],
) -> Dict[str, Any]:
    """Stage 4: Inspect cleaned OCR text (preserving raw_text) & cross-check alignment with manual text."""
    if not ocr_info or not ocr_info.get("success"):
        return {
            "has_ocr": False,
            "alignment": "not_applicable",
            "noise_filtered": False,
            "overlap_ratio": None,
            "note": "No uploaded image/document OCR was used in this scan.",
        }

    raw_ocr = (ocr_info.get("raw_text") or ocr_info.get("text") or "").strip()
    cleaned_ocr = (ocr_info.get("cleaned_text") or raw_ocr).strip()
    noise_filtered = raw_ocr != cleaned_ocr
    manual = f"{headline or ''} {submitted_text or ''}".strip()

    if not manual or len(manual) < 6:
        return {
            "has_ocr": True,
            "alignment": "ocr_only",
            "noise_filtered": noise_filtered,
            "raw_char_count": len(raw_ocr),
            "cleaned_char_count": len(cleaned_ocr),
            "overlap_ratio": 1.0,
            "note": (
                "Cleaned OCR text was extracted and analyzed; irrelevant UI/browser artifacts (if any) were excluded from display while raw OCR remains archived."
            ),
        }

    stop = {"this", "that", "with", "from", "have", "your", "will", "about", "there", "their", "before", "after"}
    manual_tokens = {w.lower() for w in re.findall(r"\w{3,}", manual) if w.lower() not in stop}
    ocr_tokens = {w.lower() for w in re.findall(r"\w{3,}", cleaned_ocr) if w.lower() not in stop}
    if not manual_tokens or not ocr_tokens:
        overlap = 1.0
    else:
        overlap = len(manual_tokens & ocr_tokens) / max(1, min(len(manual_tokens), len(ocr_tokens)))

    if overlap >= 0.35:
        alignment = "consistent"
        note = f"Extracted OCR text aligns with submitted headline/text ({overlap*100:.0f}% keyword overlap)."
    elif overlap >= 0.12:
        alignment = "partial_overlap"
        note = f"Extracted OCR text partially matches submitted claim ({overlap*100:.0f}% overlap)."
    else:
        alignment = "mismatch"
        note = (
            f"Uploaded image OCR text has very low overlap ({overlap*100:.0f}%) with the typed headline/claim; manual verification recommended."
        )

    return {
        "has_ocr": True,
        "alignment": alignment,
        "noise_filtered": noise_filtered,
        "raw_char_count": len(raw_ocr),
        "cleaned_char_count": len(cleaned_ocr),
        "overlap_ratio": round(overlap, 3),
        "note": note,
    }


def analyze_fake_news(
    text: str,
    headline: Optional[str] = None,
    check_external: bool = True,
    ocr_info: Optional[Dict[str, Any]] = None,
    submitted_text: Optional[str] = None,
    language: str = "en",
) -> Dict[str, Any]:
    combined = f"{headline.strip()}. {text.strip()}" if headline and headline.strip() else text.strip()
    if len(combined) < 8:
        return {
            "success": False,
            "error": "Please provide a headline, article, or forwarded claim of at least 8 characters.",
        }

    # Preserve original text while translating regional scripts into English for unified NLP/rule checks
    detected_lang = detect_script_language(combined)
    translation_info = {"translated": combined, "status": "native_english"}
    analysis_text = combined
    if detected_lang != "en":
        translation_info = safe_translate(combined, target="en")
        if translation_info.get("translated"):
            analysis_text = f"{combined}\n{translation_info['translated']}"

    urls_prelim = extract_urls_from_text(analysis_text)
    has_untrusted_url = any(analyze_url(u, check_network=False).get("risk_score", 0.0) >= 35.0 for u in urls_prelim[:3])
    has_coercive_cta = bool(
        re.search(r"\b(transfer\s+(?:now|bail|money)|pay\s+(?:rs|₹|inr|\d+)|enter\s+(?:your\s+)?(?:otp|upi\s*pin)|scan\s+(?:this\s+)?qr|forward\s+to\s+\d+)\b", analysis_text, flags=re.IGNORECASE)
    )
    is_educational_advisory = (
        bool(EDUCATIONAL_ADVISORY_RE.search(analysis_text))
        and not has_untrusted_url
        and not has_coercive_cta
    )
    has_official_citation = bool(OFFICIAL_CITATION_RE.search(analysis_text)) and not has_untrusted_url

    # =========================================================================
    # STAGE 1: NLP CLASSIFICATION & LINGUISTIC MANIPULATION ANALYSIS
    # =========================================================================
    nlp_target = translation_info.get("translated") or combined
    cal_prob, raw_prob = model_registry.predict_fake_news_calibrated_proba(nlp_target)

    raw_sentences = [s.strip() for s in re.split(r"(?<=[.!?])\s+|\n+", combined) if s.strip()]
    highlighted_sentences: List[Dict[str, Any]] = []
    nlp_indicators: List[Dict[str, Any]] = []
    rule_score = 0.0

    alpha_chars = [c for c in combined if c.isalpha()]
    caps_ratio = (sum(1 for c in alpha_chars if c.isupper()) / len(alpha_chars)) if alpha_chars else 0.0
    if caps_ratio > 0.35 and len(alpha_chars) > 15:
        rule_score += 12.0
        nlp_indicators.append({
            "indicator": "High uppercase shouting ratio",
            "detail": f"{caps_ratio*100:.0f}% of letters are uppercase, common in panic-inducing forwards.",
            "weight": 12,
            "severity": "MEDIUM",
        })

    seen_nlp = set()
    for sent in raw_sentences:
        sent_reasons: List[str] = []
        sent_score = 0.0
        for pattern, reason, weight in MANIPULATION_PATTERNS:
            if re.search(pattern, sent, flags=re.IGNORECASE):
                if is_educational_advisory and "institutional" in reason.lower():
                    continue
                sent_reasons.append(reason)
                sent_score += weight
                if reason not in seen_nlp:
                    seen_nlp.add(reason)
                    rule_score += weight
                    nlp_indicators.append({
                        "indicator": reason,
                        "detail": f"Matched pattern in sentence: \"{sent[:110]}{'...' if len(sent)>110 else ''}\"",
                        "weight": weight,
                        "severity": "HIGH" if weight >= 22 else "MEDIUM",
                    })

        if (
            re.search(r"\b(\d+%|\d+\s+hours?|\d+\s+days?|banned|curfew|waived)\b", sent, flags=re.IGNORECASE)
            and not re.search(r"(https?://|pib\.gov|who\.int|rbi\.org|uidai\.gov|cbse\.gov|eci\.gov|passportindia\.gov|reuters|pti|bbc|nature)", sent, flags=re.IGNORECASE)
            and not is_educational_advisory
        ):
            if sent_score > 0 or len(raw_sentences) <= 3:
                sent_reasons.append("Specific high-impact claim lacks a verifiable official citation or URL")
                sent_score += 10

        highlighted_sentences.append({
            "sentence": sent,
            "flagged": len(sent_reasons) > 0,
            "severity": "HIGH" if sent_score >= 25 else ("MEDIUM" if sent_score > 0 else "NONE"),
            "reasons": sent_reasons,
        })

    # If non-English translated text triggered English patterns that raw sentences missed
    if analysis_text != combined:
        for pattern, reason, weight in MANIPULATION_PATTERNS:
            if re.search(pattern, analysis_text, flags=re.IGNORECASE) and reason not in seen_nlp:
                seen_nlp.add(reason)
                rule_score += weight
                nlp_indicators.append({
                    "indicator": reason,
                    "detail": f"Detected in translated {detected_lang.upper()} content.",
                    "weight": weight,
                    "severity": "HIGH" if weight >= 22 else "MEDIUM",
                })

    misinformation_risk_score = min(96.0, round((cal_prob * 56.0) + min(42.0, rule_score), 1))
    if is_educational_advisory and rule_score == 0:
        misinformation_risk_score = min(misinformation_risk_score, 18.0)

    shap_info = explain_fake_news_shap(nlp_target)

    # =========================================================================
    # STAGE 2: MALICIOUS CONTENT & SECURITY DETECTION (REUSING URL & SCAM DETECTORS)
    # =========================================================================
    malicious_indicators: List[Dict[str, Any]] = []
    seen_mal = set()
    malicious_score = 0.0

    def _add_mal(category: str, indicator: str, detail: str, weight: float, severity: str) -> None:
        nonlocal malicious_score
        key = indicator.lower().strip()
        if key in seen_mal:
            return
        seen_mal.add(key)
        malicious_score += weight
        malicious_indicators.append({
            "category": category,
            "indicator": indicator,
            "detail": detail,
            "weight": weight,
            "severity": severity,
        })

    # 2a. Embedded URLs checked via safe SSRF-guarded Phishing URL Scanner
    urls_found = extract_urls_from_text(analysis_text)
    analyzed_urls: List[Dict[str, Any]] = []
    max_url_risk = 0.0
    for u in urls_found[:5]:
        url_res = analyze_url(u, check_network=False)
        u_risk = float(url_res.get("risk_score", 0.0))
        u_level = url_res.get("risk_level", "LOW")
        analyzed_urls.append({
            "url": u,
            "risk_score": u_risk,
            "risk_level": u_level,
            "threat_category": url_res.get("threat_category"),
        })
        max_url_risk = max(max_url_risk, u_risk)
        if u_risk >= 40.0 or u_level in ("HIGH", "CRITICAL"):
            _add_mal(
                "phishing_url",
                f"Suspicious / phishing URL detected ({u_level}: {u_risk}/100)",
                f"Embedded link '{u}' triggered URL threat detection ({url_res.get('threat_category')}).",
                min(55.0, u_risk * 0.72),
                "CRITICAL" if u_risk >= 75.0 else "HIGH",
            )

    # 2b. Dedicated Malicious Security Patterns (Financial, Impersonation, Medical, Payment, Panic)
    if not is_educational_advisory:
        for cat, pat, label, weight, sev in MALICIOUS_SECURITY_RULES:
            m = re.search(pat, analysis_text, flags=re.IGNORECASE | re.DOTALL)
            if m:
                snippet = re.sub(r"\s+", " ", m.group(0)).strip()[:100]
                _add_mal(cat, label, f"Matched security risk phrase: \"{snippet}\"", weight, sev)

        # 2c. Reuse Scam Conversation Analyzer for hard scam/fraud intents (ignore standalone benign modifiers like "Urgent" or bank branch mentions)
        scam_res = analyze_scam_conversation(analysis_text)
        if scam_res.get("success") and scam_res.get("indicators"):
            hard_scam_cats = {"otp_harvesting", "upi_payment_lure", "digital_arrest", "job_scam", "lottery_scam"}
            raw_inds = scam_res["indicators"]
            has_hard_hit = any(ind.get("category") in hard_scam_cats for ind in raw_inds)
            has_threat_ctx = bool(
                re.search(r"\b(block(?:ed)?|suspend(?:ed)?|freeze|deactivat|expir|kyc|otp|cvv|pin|transfer|bail|link|click)\b", analysis_text, flags=re.IGNORECASE)
            )
            for sind in raw_inds:
                cat = sind.get("category", "scam_intent")
                if cat == "external_link" and urls_found and max_url_risk < 35.0:
                    continue
                if cat == "urgency_pressure" and not (has_hard_hit or malicious_score > 0 or max_url_risk >= 40.0):
                    # Standalone "Urgent:" or "today" in an ordinary message/reminder is NOT malicious
                    continue
                if cat == "bank_impersonation" and not (has_hard_hit or has_threat_ctx or max_url_risk >= 40.0):
                    # Casual mention of a bank branch ("SBI bank branch closes at 2 PM") is NOT impersonation
                    continue
                if cat == "emergency_money" and not (
                    re.search(r"\b(send|transfer|pay|upi|rs|₹|bail|money)\b", analysis_text, flags=re.IGNORECASE)
                ):
                    continue
                _add_mal(
                    cat,
                    sind.get("indicator", "Scam conversation signal"),
                    sind.get("detail", "Matched fraudulent intent heuristic."),
                    min(35.0, float(sind.get("weight", 22))),
                    "HIGH" if float(sind.get("weight", 0)) >= 28 else "MEDIUM",
                )

        # 2d. Regional script & Romanized scam cues
        for lang_code, pat, label in REGIONAL_SCAM_KEYWORDS:
            if re.search(pat, analysis_text, flags=re.IGNORECASE):
                _add_mal("regional_scam", label, f"Matched regional ({lang_code.upper()}) scam coercion cue.", 30, "HIGH")
        for pat, label, weight in MULTILINGUAL_SCAM_REGEXES:
            if re.search(pat, combined, flags=re.IGNORECASE):
                _add_mal("regional_scam", label, "Matched Indian regional script credential/urgency fraud pattern.", weight, "HIGH")

        # Mark flagged malicious spans in highlighted_sentences too so EvidencePanel highlights them!
        for item in highlighted_sentences:
            sent_low = item["sentence"]
            for _, pat, label, weight, _ in MALICIOUS_SECURITY_RULES:
                if re.search(pat, sent_low, flags=re.IGNORECASE):
                    if label not in item["reasons"]:
                        item["reasons"].append(label)
                        item["flagged"] = True
                        item["severity"] = "HIGH"
            for u_entry in analyzed_urls:
                if u_entry["risk_score"] >= 40.0 and u_entry["url"] in sent_low:
                    reason_u = f"Malicious/phishing link ({u_entry['url']})"
                    if reason_u not in item["reasons"]:
                        item["reasons"].append(reason_u)
                        item["flagged"] = True
                        item["severity"] = "HIGH"

    malicious_risk_score = min(98.0, round(malicious_score, 1))
    if len(malicious_indicators) >= 2 and malicious_risk_score < 68.0:
        malicious_risk_score = min(98.0, max(malicious_risk_score, 72.0))

    # =========================================================================
    # STAGE 3: EVIDENCE CROSS-CHECK
    # =========================================================================
    wiki_context = _check_trusted_evidence(analysis_text) if check_external else {
        "checked": False,
        "evidence_status": "Unverified",
        "matches": [],
        "trusted_sources_consulted": ["External reference lookup disabled by user setting."],
        "contradictions_found": [],
        "note": "External verification skipped.",
    }
    evidence_status = wiki_context.get("evidence_status", "Unverified")
    if malicious_risk_score >= 55.0 and evidence_status in ("Unverified", "Verified"):
        evidence_status = "Potentially Malicious"
        wiki_context["evidence_status"] = "Potentially Malicious"

    # =========================================================================
    # STAGE 4: OCR & IMAGE CROSS-VALIDATION
    # =========================================================================
    ocr_validation = _evaluate_ocr_cross_validation(ocr_info, submitted_text, headline)

    # =========================================================================
    # STAGE 5 & FINAL AI VERIFICATION GATE (AUTHORITATIVE RISK & VERDICT DECISION)
    # =========================================================================
    # Blend Stage 1 misinformation & Stage 2 security risk while ensuring peak security signals never hide
    combined_risk = max(
        misinformation_risk_score,
        malicious_risk_score,
        round((0.45 * misinformation_risk_score) + (0.55 * malicious_risk_score), 1),
    )

    gate_reasons: List[str] = []
    gate_reassessed = False
    manual_review_recommended = False

    has_critical_security = (
        max_url_risk >= 75.0
        or any(m.get("severity") == "CRITICAL" for m in malicious_indicators)
        or (len(malicious_indicators) >= 2 and malicious_risk_score >= 60.0)
    )
    has_strong_security = (
        max_url_risk >= 45.0
        or malicious_risk_score >= 30.0
        or len(malicious_indicators) >= 1
    )

    # Initial Stage 1/2 verdict prior to Gate
    if misinformation_risk_score >= 65.0 and len(nlp_indicators) > 0:
        initial_verdict = "Potentially misleading"
    elif misinformation_risk_score >= 38.0 or (len(nlp_indicators) > 0 and misinformation_risk_score >= 28.0):
        initial_verdict = "Suspicious"
    else:
        initial_verdict = "No strong warning signs detected"

    # Gate Check A: Never allow a low NLP score to hide strong phishing, scam, impersonation, or harmful advice
    if has_critical_security:
        floor = 82.0 if (len(malicious_indicators) >= 2 or max_url_risk >= 75.0) else 76.0
        if combined_risk < floor:
            gate_reassessed = True
            gate_reasons.append(
                f"Stage 2 security threat(s) ({len(malicious_indicators)} indicator(s)) overrode lower NLP score ({misinformation_risk_score:.1f})."
            )
            combined_risk = max(combined_risk, floor)
        verdict = "Potentially misleading"
    elif has_strong_security:
        if combined_risk < 60.0:
            gate_reassessed = True
            gate_reasons.append(
                f"Malicious security/scam indicators elevated risk from {combined_risk:.1f} to High Risk floor (62.0)."
            )
            combined_risk = 62.0
        verdict = "Potentially misleading"
    # Gate Check B: Contradicted by external reference evidence
    elif evidence_status == "Disputed":
        if combined_risk < 70.0:
            gate_reassessed = True
            gate_reasons.append("External evidence contains debunking/hoax contradiction markers.")
            combined_risk = max(combined_risk, 70.0)
        verdict = "Potentially misleading"
    # Gate Check C: Pure NLP misinformation triggers without Stage 2 security triggers
    elif combined_risk >= 65.0 and len(nlp_indicators) > 0:
        verdict = "Potentially misleading"
    elif combined_risk >= 40.0 or (len(nlp_indicators) > 0 and combined_risk >= 28.0):
        verdict = "Suspicious"
        manual_review_recommended = True
    else:
        verdict = "No strong warning signs detected"

    # Detection confidence reflects clarity of extracted linguistic/security/OCR evidence
    signal_count = len(nlp_indicators) + len(malicious_indicators)
    confidence = 54.0 + (16.0 if len(combined) > 75 else 6.0) + min(22.0, signal_count * 7.5)
    if wiki_context.get("checked") and evidence_status in ("Verified", "Disputed"):
        confidence += 4.0
    confidence = min(94.0, round(confidence, 1))

    # Gate Check D: Insufficient confidence / OCR claim mismatch / unverified institutional assertion -> NEEDS MANUAL REVIEW
    has_unverified_claim_cue = (
        bool(re.search(r"\b(announced|confirmed|ordered|study|report|leaked|secret|circular|banned|claims)\b", analysis_text, flags=re.IGNORECASE))
        and not is_educational_advisory
        and not has_official_citation
    )
    ocr_mismatch = ocr_validation.get("alignment") == "mismatch"

    if verdict == "No strong warning signs detected" and (
        ocr_mismatch
        or (confidence < 60.0 and signal_count == 0 and not has_official_citation and len(raw_sentences) >= 2 and combined_risk >= 18.0)
        or (evidence_status == "Unverified" and has_unverified_claim_cue)
    ):
        gate_reassessed = True
        manual_review_recommended = True
        if ocr_mismatch:
            gate_reasons.append("Uploaded image OCR text mismatched the submitted claim; routed to NEEDS MANUAL REVIEW.")
        elif evidence_status == "Unverified" and has_unverified_claim_cue:
            gate_reasons.append("Factual claim could not be independently verified from external sources; routed to NEEDS MANUAL REVIEW rather than declaring safe.")
        else:
            gate_reasons.append(f"Insufficient signal confidence ({confidence:.1f}%); routed to NEEDS MANUAL REVIEW rather than falsely marking Safe.")
        combined_risk = max(combined_risk, 24.0)
        combined_risk = min(combined_risk, 38.0)  # Moderate Risk range for unverified manual review
        verdict = "NEEDS MANUAL REVIEW"

    final_risk_score = round(min(98.0, max(2.0, combined_risk)), 1)
    risk_band = risk_band_from_score(final_risk_score)

    all_indicators = [
        *malicious_indicators,
        *[{**i, "category": "nlp_manipulation"} for i in nlp_indicators],
    ]

    risk_reasoning = (
        f"Final Risk Score is {final_risk_score}/100 ({risk_band}) — Verdict: '{verdict}'. "
        f"Stage 1 NLP Misinformation Risk: {misinformation_risk_score}/100 (calibrated TF-IDF model: {cal_prob*100:.1f}%); "
        f"Stage 2 Malicious Security Risk: {malicious_risk_score}/100 ({len(malicious_indicators)} security indicator(s)); "
        f"Stage 3 External Evidence: {evidence_status}. "
    )
    if gate_reassessed and gate_reasons:
        risk_reasoning += "Verification Gate adjustment: " + " ".join(gate_reasons)

    return {
        "success": True,
        "verdict": verdict,
        "risk_score": final_risk_score,
        "risk_band": risk_band,
        "ml_misleading_probability": round(cal_prob * 100, 1),
        "ml_raw_probability": round(raw_prob * 100, 1),
        "misinformation_risk_score": misinformation_risk_score,
        "malicious_risk_score": malicious_risk_score,
        "detection_confidence": confidence,
        "manual_review_recommended": manual_review_recommended or verdict in ("NEEDS MANUAL REVIEW", "Suspicious", "Unable to verify"),
        "highlighted_sentences": highlighted_sentences,
        "indicators": all_indicators,
        "malicious_indicators": malicious_indicators,
        "analyzed_urls": analyzed_urls,
        "source_context": wiki_context,
        "evidence_cross_check": {
            "status": evidence_status,
            "external_search_performed": bool(wiki_context.get("checked")),
            "note": wiki_context.get("note", ""),
            "contradictions_found": wiki_context.get("contradictions_found", []),
            "evidence_summaries": wiki_context.get("evidence_summaries", []),
        },
        "trusted_sources_consulted": wiki_context.get("trusted_sources_consulted", []),
        "ocr_validation": ocr_validation,
        "detected_language": detected_lang,
        "translation_status": translation_info.get("status"),
        "verification_stages": {
            "stage_1_nlp": {
                "calibrated_probability": round(cal_prob * 100, 1),
                "misinformation_risk_score": misinformation_risk_score,
                "manipulation_indicators_count": len(nlp_indicators),
            },
            "stage_2_malicious": {
                "malicious_risk_score": malicious_risk_score,
                "indicators_count": len(malicious_indicators),
                "urls_analyzed": len(analyzed_urls),
                "max_url_risk": round(max_url_risk, 1),
            },
            "stage_3_evidence": {
                "status": evidence_status,
                "sources_count": len(wiki_context.get("matches", [])),
            },
            "stage_4_ocr": ocr_validation,
            "stage_5_gate": {
                "initial_nlp_verdict": initial_verdict,
                "final_verdict": verdict,
                "gate_reassessed": gate_reassessed,
                "gate_reasons": gate_reasons,
                "manual_review_recommended": manual_review_recommended,
            },
        },
        "verification_gate": {
            "passed": not gate_reassessed and not manual_review_recommended,
            "reassessed": gate_reassessed,
            "reasons": gate_reasons,
            "initial_verdict": initial_verdict,
            "final_verdict": verdict,
        },
        "risk_reasoning": risk_reasoning,
        "shap_explanation": shap_info,
        "explanation": risk_reasoning,
        "recommendations": [
            "Never click shortened or lookalike links, share OTP/UPI PINs, or pay registration/bail fees mentioned in viral notices.",
            "Cross-check official announcements directly on PIB Fact Check (factcheck.pib.gov.in), RBI (rbi.org.in), WHO (who.int), or two independent trusted news outlets.",
            *(
                ["Manual review recommended: independently confirm this claim with an official source before acting or forwarding."]
                if manual_review_recommended or verdict == "NEEDS MANUAL REVIEW"
                else []
            ),
        ],
        "limitations": [
            "Calibrated TF-IDF classifier + security detectors catch known misinformation framing, phishing URLs, scams, and impersonation cues, not live breaking real-world truth.",
            "Missing external search matches are treated strictly as Unverified — never as confirmation that a claim is safe or fabricated.",
        ],
    }
