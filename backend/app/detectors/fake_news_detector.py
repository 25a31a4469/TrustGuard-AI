"""
Fake News & Misinformation Analyzer.

Combines:
1. Trained TF-IDF + LogisticRegression baseline classifier
2. Linguistic & emotional manipulation analysis (urgency, forward chains, unverified authority invocations)
3. Sentence-level suspicious highlight extraction with explicit verification reasons
4. Optional safe public Wikipedia summary search (2.5s timeout) — never auto-classifies unverified claims as fake.
"""

from typing import Any, Dict, List, Optional
import re
import httpx

from app.services.ml_trainer import model_registry
from app.services.shap_explainer import explain_fake_news_shap


MANIPULATION_PATTERNS = [
    (r"\b(forward|share)\s+(this|to)\s+\d+\s*(groups?|contacts?|people)\b", "Viral forwarding chain pressure", 24),
    (r"\b(before\s+(it\s+is\s+)?deleted|mainstream\s+media\s+won'?t\s+show|authorities\s+hiding)\b", "Conspiracy / suppression framing", 22),
    (r"\b(100%\s*proven|miracle\s+cure|doctors\s+hate|secret\s+remedy|instantly\s+cures?)\b", "Unproven medical/miracle claim phrasing", 25),
    (r"\b(who\s+confirmed|nasa\s+confirmed|rbi\s+announced|supreme\s+court\s+ordered)\b", "Unverified institutional authority claim — requires primary source check", 16),
    (r"\b(free\s+(laptop|recharge|iphone|cash|subsidy)|yojana\s+202\d)\b", "Suspicious free-benefit / scheme bait", 22),
    (r"\b(breaking|shocking|exposed|urgent\s+alert|unbelievable|deadly\s+poison)\b", "Emotionally charged / sensationalist trigger words", 14),
    (r"!!+", "Excessive exclamation punctuation designed to provoke urgency", 10),
]


def _check_wikipedia_context(query_text: str) -> Dict[str, Any]:
    """Optional lightweight context lookup from Wikipedia OpenSearch API (strictly read-only, 2.5s timeout)."""
    words = [w for w in re.findall(r"[A-Za-z0-9]{3,}", query_text) if w.lower() not in {"breaking", "shocking", "urgent", "alert", "forward", "share", "confirmed"}]
    if len(words) < 2:
        return {"checked": False, "matches": [], "note": "Insufficient named keywords for reference lookup."}
    search_q = " ".join(words[:5])
    try:
        with httpx.Client(timeout=2.5) as client:
            resp = client.get(
                "https://en.wikipedia.org/w/api.php",
                params={"action": "opensearch", "search": search_q, "limit": 3, "namespace": 0, "format": "json"},
                headers={"User-Agent": "TrustGuardAI/1.0 (CyberSafetyEducationalTool)"},
            )
            if resp.status_code == 200:
                data = resp.json()
                titles = data[1] if len(data) > 1 else []
                links = data[3] if len(data) > 3 else []
                matches = [{"title": t, "url": u} for t, u in zip(titles, links)]
                return {
                    "checked": True,
                    "query": search_q,
                    "matches": matches,
                    "note": "Reference encyclopedia topics retrieved for context (does not verify breaking claims on its own).",
                }
    except Exception:
        pass
    return {
        "checked": False,
        "matches": [],
        "note": "External reference lookup unavailable or timed out; classification relies on linguistic & ML analysis.",
    }


def analyze_fake_news(
    text: str,
    headline: Optional[str] = None,
    check_external: bool = True,
) -> Dict[str, Any]:
    combined = f"{headline.strip()}. {text.strip()}" if headline and headline.strip() else text.strip()
    if len(combined) < 8:
        return {
            "success": False,
            "error": "Please provide a headline, article, or forwarded claim of at least 8 characters.",
        }

    model_registry.ensure_models_loaded()
    ml_prob_misleading = float(model_registry.fake_news_pipeline.predict_proba([combined])[0][1])

    # Split into sentences and score each
    raw_sentences = [s.strip() for s in re.split(r"(?<=[.!?])\s+|\n+", combined) if s.strip()]
    highlighted_sentences: List[Dict[str, Any]] = []
    indicator_hits: List[Dict[str, Any]] = []
    rule_score = 0.0

    # Check ALL CAPS ratio
    alpha_chars = [c for c in combined if c.isalpha()]
    caps_ratio = (sum(1 for c in alpha_chars if c.isupper()) / len(alpha_chars)) if alpha_chars else 0.0
    if caps_ratio > 0.35 and len(alpha_chars) > 15:
        rule_score += 12.0
        indicator_hits.append({
            "indicator": "High uppercase shouting ratio",
            "detail": f"{caps_ratio*100:.0f}% of letters are uppercase, common in panic-inducing forwards.",
            "weight": 12,
        })

    seen_labels = set()
    for sent in raw_sentences:
        sent_reasons: List[str] = []
        sent_score = 0.0
        for pattern, reason, weight in MANIPULATION_PATTERNS:
            if re.search(pattern, sent, flags=re.IGNORECASE):
                sent_reasons.append(reason)
                sent_score += weight
                if reason not in seen_labels:
                    seen_labels.add(reason)
                    rule_score += weight
                    indicator_hits.append({
                        "indicator": reason,
                        "detail": f"Matched pattern in sentence: \"{sent[:110]}{'...' if len(sent)>110 else ''}\"",
                        "weight": weight,
                    })

        # Unsourced numerical/medical/legal claims without citation
        if re.search(r"\b(\d+%|\d+\s+hours?|\d+\s+days?|banned|curfew|waived)\b", sent, flags=re.IGNORECASE) and not re.search(r"(https?://|pib\.gov|who\.int|rbi\.org|reuters|pti|bbc)", sent, flags=re.IGNORECASE):
            if sent_score > 0 or len(raw_sentences) <= 3:
                sent_reasons.append("Specific high-impact claim lacks a verifiable official citation or URL")
                sent_score += 10

        highlighted_sentences.append({
            "sentence": sent,
            "flagged": len(sent_reasons) > 0,
            "severity": "HIGH" if sent_score >= 25 else ("MEDIUM" if sent_score > 0 else "NONE"),
            "reasons": sent_reasons,
        })

    # External reference context (never treats missing proof as fake!)
    wiki_context = _check_wikipedia_context(combined) if check_external else {
        "checked": False, "matches": [], "note": "External verification skipped."
    }

    # Combine ML probability + linguistic manipulation rules
    risk_score = min(96.0, (ml_prob_misleading * 52.0) + min(48.0, rule_score))

    # Determine honest verdict per specification:
    # "Potentially misleading", "Suspicious", "No strong warning signs detected", "Unable to verify"
    has_manipulation = len(indicator_hits) > 0
    if risk_score >= 65.0 and has_manipulation:
        verdict = "Potentially misleading"
    elif risk_score >= 38.0 or (has_manipulation and risk_score >= 28.0):
        verdict = "Suspicious"
    elif not wiki_context.get("checked") and re.search(r"\b(announced|confirmed|ordered|study|report)\b", combined, flags=re.IGNORECASE):
        verdict = "Unable to verify"
    else:
        verdict = "No strong warning signs detected"

    confidence = 52.0 + (18.0 if len(combined) > 80 else 6.0) + (14.0 if has_manipulation else 8.0)
    confidence = min(89.0, confidence)
    shap_info = explain_fake_news_shap(combined)

    return {
        "success": True,
        "verdict": verdict,
        "risk_score": round(risk_score, 1),
        "ml_misleading_probability": round(ml_prob_misleading * 100, 1),
        "detection_confidence": round(confidence, 1),
        "highlighted_sentences": highlighted_sentences,
        "indicators": indicator_hits,
        "source_context": wiki_context,
        "shap_explanation": shap_info,
        "explanation": (
            f"Classified as '{verdict}' based on TF-IDF misinformation baseline score ({ml_prob_misleading*100:.0f}%) "
            f"and {len(indicator_hits)} linguistic manipulation/claim-verification indicator(s). "
            "Claims without verifiable primary sources are flagged for manual verification rather than automatically declared fabricated."
        ),
        "recommendations": [
            "Cross-check official announcements on PIB Fact Check (factcheck.pib.gov.in), RBI, WHO, or established news wire portals.",
            "Do not forward unverified health, financial, or emergency alerts until confirmed by two independent trusted sources.",
            "Be skeptical of messages demanding you forward to groups or claiming authorities are 'deleting' the post.",
        ],
        "limitations": [
            "Baseline NLP classifier detects sensationalism and common misinformation framing, not live real-world event truth.",
            "Absence of manipulation markers does not guarantee factual accuracy; always verify primary sources.",
        ],
    }
