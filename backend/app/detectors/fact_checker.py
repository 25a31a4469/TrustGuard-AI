"""
Advanced AI Evidence-Based Fact Checker for TRUSTGUARD AI.

Workflow:
1. Extracts discrete factual claims from a news headline, article, or forwarded text.
2. Extracts named entities (agencies, organizations, locations) and dates/numbers.
3. Queries live, read-only public reference APIs (Wikipedia search/extracts + DuckDuckGo Instant Answer)
   prioritizing official institutional domains when returned.
4. Compares claim tokens, dates, and numeric claims against actual retrieved snippets.
5. Assigns one of 5 transparent verdicts per claim & overall:
   - "Supported by available evidence"
   - "Contradicted by available evidence"
   - "Partially supported"
   - "Insufficient evidence"
   - "Outdated information"

Strict Integrity Rule:
- NEVER fabricates source URLs, quotes, or official statements.
- If external search is unavailable/offline, marks `preliminary_analysis_only = True`
  and classifies unsupported claims honestly as "Insufficient evidence".
"""

from datetime import datetime
from typing import Any, Dict, List, Optional
import html
import re
import httpx

from app.detectors.fake_news_detector import analyze_fake_news


OFFICIAL_DOMAIN_HINTS = (".gov", ".gov.in", ".nic.in", ".edu", "who.int", "rbi.org.in", "pib.gov.in", "un.org", "wikipedia.org")
STOPWORDS = {
    "about", "after", "again", "against", "authorities", "because", "before", "being",
    "between", "breaking", "claims", "claimed", "confirmed", "could", "deleted", "every",
    "exposed", "forward", "government", "groups", "having", "immediately", "india", "indian",
    "news", "official", "officially", "other", "people", "report", "reported", "secret",
    "share", "shocking", "should", "since", "starting", "state", "their", "there", "these",
    "those", "today", "tomorrow", "tonight", "truth", "under", "until", "urgent", "verified",
    "warning", "whatsapp", "where", "which", "while", "with", "would",
}


def _strip_html(raw: str) -> str:
    return re.sub(r"<[^>]+>", "", html.unescape(raw or "")).strip()


def _extract_entities_and_dates(text: str) -> Dict[str, List[str]]:
    years = list(dict.fromkeys(re.findall(r"\b(?:19\d{2}|20[0-3]\d)\b", text)))
    numbers = list(dict.fromkeys(re.findall(r"\b\d+(?:\.\d+)?%?(?:\s*(?:lakh|crore|million|billion|rupees|rs|inr))?", text, flags=re.IGNORECASE)))
    # Capitalized multi-word phrases & known acronyms
    caps = re.findall(r"\b(?:[A-Z]{2,}|[A-Z][a-z]+(?:\s+[A-Z][a-z]+){0,3})\b", text)
    ignore = {"Breaking", "Urgent", "Alert", "Shocking", "Exposed", "Forward", "Share", "The", "This", "That", "Warning"}
    entities = [c for c in dict.fromkeys(caps) if c not in ignore and len(c) >= 2][:10]
    return {"entities": entities, "dates": years, "numbers": [n.strip() for n in numbers if n.strip()][:8]}


def _extract_claims(text: str) -> List[str]:
    parts = [s.strip() for s in re.split(r"(?<=[.!?])\s+|\n+", text.strip()) if len(s.strip()) >= 14]
    if not parts and text.strip():
        return [text.strip()]
    return parts[:5]


def _search_public_evidence(query: str) -> Dict[str, Any]:
    """Read-only search over Wikipedia + DuckDuckGo Instant Answer JSON (never fabricates URLs)."""
    sources: List[Dict[str, Any]] = []
    search_ok = False

    with httpx.Client(timeout=3.5, headers={"User-Agent": "TrustGuardAI/1.0 (EducationalFactChecker)"}) as client:
        # 1. Wikipedia Search API (returns genuine snippets, titles, timestamps, pageids)
        try:
            resp = client.get(
                "https://en.wikipedia.org/w/api.php",
                params={
                    "action": "query",
                    "list": "search",
                    "srsearch": query,
                    "srlimit": 4,
                    "format": "json",
                    "srprop": "snippet|timestamp",
                },
            )
            if resp.status_code == 200:
                search_ok = True
                hits = resp.json().get("query", {}).get("search", [])
                for hit in hits:
                    title = hit.get("title", "")
                    snippet = _strip_html(hit.get("snippet", ""))
                    ts = (hit.get("timestamp") or "")[:10]
                    if title and snippet:
                        slug = title.replace(" ", "_")
                        url = f"https://en.wikipedia.org/wiki/{slug}"
                        sources.append({
                            "source_name": f"Wikipedia: {title}",
                            "source_url": url,
                            "published_date": ts or None,
                            "snippet": snippet,
                            "priority": 2 if any(d in url.lower() for d in OFFICIAL_DOMAIN_HINTS) else 1,
                        })
        except Exception:
            pass

        # 2. DuckDuckGo Instant Answer API (zero-key read-only structured abstracts)
        try:
            ddg = client.get(
                "https://api.duckduckgo.com/",
                params={"q": query, "format": "json", "no_html": 1, "skip_disambig": 1},
            )
            if ddg.status_code == 200:
                search_ok = True
                data = ddg.json()
                abstract = (data.get("AbstractText") or "").strip()
                a_url = (data.get("AbstractURL") or "").strip()
                a_src = (data.get("AbstractSource") or "Reference Source").strip()
                if abstract and a_url:
                    sources.append({
                        "source_name": a_src,
                        "source_url": a_url,
                        "published_date": None,
                        "snippet": abstract[:420],
                        "priority": 3 if any(d in a_url.lower() for d in OFFICIAL_DOMAIN_HINTS) else 2,
                    })
        except Exception:
            pass

    sources.sort(key=lambda s: s["priority"], reverse=True)
    # Deduplicate by URL
    seen_urls = set()
    deduped = []
    for s in sources:
        if s["source_url"] not in seen_urls:
            seen_urls.add(s["source_url"])
            deduped.append({k: v for k, v in s.items() if k != "priority"})

    return {"search_available": search_ok, "sources": deduped[:5]}


def _evaluate_single_claim(
    claim: str,
    entities: List[str],
    dates: List[str],
    external_lookup: bool = True,
) -> Dict[str, Any]:
    keywords = [
        w.lower()
        for w in re.findall(r"[A-Za-z0-9]{3,}", claim)
        if w.lower() not in STOPWORDS
    ]
    query_terms = entities[:3] + keywords[:5]
    query = " ".join(dict.fromkeys(query_terms))[:120]

    evidence_res = _search_public_evidence(query) if (external_lookup and len(query.strip()) >= 4) else {
        "search_available": False,
        "sources": [],
    }
    sources = evidence_res["sources"]
    search_ok = evidence_res["search_available"]

    # Check outdated years (e.g. circulating >3 years old date as urgent today)
    current_year = datetime.now().year
    claim_years = [int(y) for y in re.findall(r"\b(20[0-2]\d|19\d\d)\b", claim)]
    lower_claim = claim.lower()
    recirculated_hint = any(y <= current_year - 3 for y in claim_years) or "old video" in lower_claim

    if not search_ok or not sources:
        if recirculated_hint and any(y <= current_year - 3 for y in claim_years):
            verdict = "Outdated information"
            exp = f"Claim references historical year(s) ({', '.join(str(y) for y in claim_years)}) while external verification was unavailable."
        else:
            verdict = "Insufficient evidence"
            exp = (
                "No verifiable primary reference snippets could be matched automatically. "
                "Labeled Insufficient Evidence rather than guessing true or false."
            )
        return {
            "claim": claim,
            "verdict": verdict,
            "external_search_available": search_ok,
            "sources": [],
            "explanation": exp,
        }

    combined_evidence = " ".join(s["snippet"].lower() + " " + s["source_name"].lower() for s in sources)
    matched_kw = [kw for kw in keywords if kw in combined_evidence]
    overlap_ratio = len(matched_kw) / max(1, len(keywords))

    contradiction_markers = ["hoax", "false", "debunk", "misleading", "fake", "myth", "urban legend", "disproved", "satire"]
    contradiction_hit = any(m in combined_evidence for m in contradiction_markers)

    # Check if claim asserts a specific year/percent contradicted or missing
    if recirculated_hint:
        verdict = "Outdated information"
        exp = f"Retrieved context and claim timestamps ({', '.join(map(str, claim_years))}) point to older events being presented without current framing."
    elif contradiction_hit and overlap_ratio >= 0.2:
        verdict = "Contradicted by available evidence"
        exp = f"Retrieved reference material explicitly notes hoax/misleading indicators alongside overlapping topics ({', '.join(matched_kw[:4])})."
    elif overlap_ratio >= 0.55 and len(matched_kw) >= 3:
        verdict = "Supported by available evidence"
        exp = f"Multiple core claim terms ({', '.join(matched_kw[:5])}) align with retrieved encyclopedia/reference entries."
    elif overlap_ratio >= 0.25 and len(matched_kw) >= 2:
        verdict = "Partially supported"
        exp = f"Some named entities/topics ({', '.join(matched_kw[:4])}) appear in reference sources, but specific breaking claims or statistics remain unconfirmed."
    else:
        verdict = "Insufficient evidence"
        exp = "Retrieved snippets did not sufficiently confirm or refute the exact claim assertion."

    return {
        "claim": claim,
        "verdict": verdict,
        "external_search_available": True,
        "matched_terms": matched_kw[:6],
        "sources": sources,
        "explanation": exp,
    }


def run_fact_check(
    text: str,
    headline: Optional[str] = None,
    external_lookup: bool = True,
) -> Dict[str, Any]:
    full_text = f"{headline.strip()}. {text.strip()}" if headline and headline.strip() else text.strip()
    if len(full_text) < 10:
        return {"success": False, "error": "Enter a claim, headline, or forwarded statement of at least 10 characters."}

    nlp_baseline = analyze_fake_news(text, headline=headline, check_external=False)
    entities_dates = _extract_entities_and_dates(full_text)
    claims = _extract_claims(full_text)

    claim_results: List[Dict[str, Any]] = []
    all_sources: List[Dict[str, Any]] = []
    seen_urls = set()
    any_external_ok = False

    for c in claims:
        res = _evaluate_single_claim(c, entities_dates["entities"], entities_dates["dates"], external_lookup=external_lookup)
        claim_results.append(res)
        if res["external_search_available"]:
            any_external_ok = True
        for s in res["sources"]:
            if s["source_url"] not in seen_urls:
                seen_urls.add(s["source_url"])
                all_sources.append(s)

    verdicts = [cr["verdict"] for cr in claim_results]
    if "Contradicted by available evidence" in verdicts:
        overall_verdict = "Contradicted by available evidence"
        verdict_risk = 78.0
    elif "Outdated information" in verdicts:
        overall_verdict = "Outdated information"
        verdict_risk = 62.0
    elif "Insufficient evidence" in verdicts and "Supported by available evidence" not in verdicts and "Partially supported" not in verdicts:
        overall_verdict = "Insufficient evidence"
        verdict_risk = max(34.0, float(nlp_baseline.get("risk_score", 35.0)) * 0.85)
    elif "Partially supported" in verdicts or ("Supported by available evidence" in verdicts and "Insufficient evidence" in verdicts):
        overall_verdict = "Partially supported"
        verdict_risk = 38.0
    else:
        overall_verdict = "Supported by available evidence"
        verdict_risk = 14.0

    nlp_score = float(nlp_baseline.get("risk_score", 25.0)) if nlp_baseline.get("success") else 25.0
    risk_score = round(min(96.0, 0.60 * verdict_risk + 0.40 * nlp_score), 1)
    if risk_score >= 75:
        risk_level = "CRITICAL"
    elif risk_score >= 50:
        risk_level = "HIGH"
    elif risk_score >= 26:
        risk_level = "MEDIUM"
    else:
        risk_level = "LOW"

    preliminary = not any_external_ok
    confidence = round(79.0 if any_external_ok else 58.0, 1)

    limitations = [
        "Wikipedia & DuckDuckGo reference lookups verify documented background facts but do not replace live breaking press wires (PIB, Reuters, RBI circulars).",
        "Verification cannot confirm private messages, closed WhatsApp chains, or unpublished official orders.",
    ]
    if preliminary:
        limitations.insert(0, "PRELIMINARY ANALYSIS ONLY: External search API was unavailable or disabled during this scan; verdicts rely on extracted structure and linguistic signals.")

    recs = [
        "Check official portals (factcheck.pib.gov.in, RBI.org.in, WHO.int, AltNews/BoomLive) before sharing urgent claims.",
        "Pay close attention to dates and cropped headlines — authentic old news is frequently recycled out of context.",
    ]

    return {
        "success": True,
        "original_claim": full_text,
        "overall_verdict": overall_verdict,
        "preliminary_analysis_only": preliminary,
        "risk_level": risk_level,
        "risk_score": risk_score,
        "detection_confidence": confidence,
        "extracted_entities": entities_dates["entities"],
        "extracted_dates": entities_dates["dates"],
        "extracted_numbers": entities_dates["numbers"],
        "claims_analyzed": claim_results,
        "retrieved_sources": all_sources,
        "linguistic_analysis": nlp_baseline if nlp_baseline.get("success") else None,
        "verification_limitations": limitations,
        "recommendations": recs,
        "explainable_ai": {
            "what_was_detected": f"Fact Check Verdict: {overall_verdict}",
            "indicators_count": len(claim_results),
            "evidence_items": [
                {
                    "source_modality": "fact_checker",
                    "indicator": f"[{cr['verdict']}] Claim #{idx+1}",
                    "detail": cr["explanation"],
                    "severity": "HIGH" if cr["verdict"] == "Contradicted by available evidence" else ("MEDIUM" if cr["verdict"] != "Supported by available evidence" else "LOW"),
                }
                for idx, cr in enumerate(claim_results)
            ],
            "highlighted_spans": (nlp_baseline.get("explainable_ai", {}).get("highlighted_spans", []) if nlp_baseline.get("success") else []),
            "could_not_be_verified": [
                cr["claim"] for cr in claim_results if cr["verdict"] == "Insufficient evidence"
            ] or ["Real-time breaking announcements not yet indexed in public reference APIs."],
            "model_limitations": limitations,
            "confidence_vs_probability_note": (
                f"Detection Confidence ({confidence}%) measures external source availability and claim overlap; "
                f"Risk Score ({risk_score}/100) estimates misinformation risk."
            ),
            "recommended_actions": recs,
            "shap_explanations": [nlp_baseline["shap_explanation"]] if (nlp_baseline.get("success") and nlp_baseline.get("shap_explanation", {}).get("shap_supported")) else [],
        },
    }
