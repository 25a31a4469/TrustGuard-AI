"""
Cross-Modal Risk Aggregator & Explainable AI (XAI) Evidence Engine for TRUSTGUARD AI.

Connects all multimodal detectors cleanly without double-counting correlated signals:
1. Image / Screenshot -> RapidOCR/Windows OCR + Document/Receipt Forensics + Deepfake Image Forensics (YuNet/ELA/FFT) + QR/UPI Security Decoder
2. Video (.mp4/.mov/.webm) -> OpenCV Keyframes + Deepfake Video Temporal/Facial Analyzer + Audio Track Sync & Forensics
3. Audio (.wav/.mp3/.m4a) -> Librosa DSP + Acoustic RandomForest + STT + Voice Impersonation Context
4. Text / Article / Offer / Claim -> Scam Conversation + Fake News + Advanced AI Fact Checker + StudentShield AI + Regional AI
5. URL / Brand -> Safe SSRF-guarded Phishing URL Scanner + BrandGuard AI

Scoring Methodology (Documented & Transparent):
- Missing modalities are NEVER treated as safe (0); only submitted/extracted modalities enter the denominator.
- Deduplication: shared sub-signals (e.g. a QR-decoded URL triggering both QR and Phishing, or Phishing + BrandGuard on the same domain)
  use peak/blended modality fusion rather than additive double-counting.
- Base weighted risk = sum(weight_i * score_i) / sum(weight_i for active modalities).
- Corroboration Bonus: +7 pts when 2 distinct active modalities flag risk >= 45; +14 pts when 3+ flag risk >= 45.
- Peak Severity Floor: if any modality hits CRITICAL (>= 80), combined risk stays >= 0.90 * peak.
"""

from typing import Any, Dict, List, Optional
import re

from app.detectors.audio_service import analyze_audio_forensics
from app.detectors.brand_guard import analyze_brand_impersonation
from app.detectors.deepfake_image_detector import analyze_deepfake_image
from app.detectors.deepfake_video_detector import analyze_deepfake_video
from app.detectors.document_verifier import analyze_document_image
from app.detectors.fact_checker import run_fact_check
from app.detectors.fake_news_detector import analyze_fake_news
from app.detectors.phishing_detector import analyze_url
from app.detectors.qr_upi_scanner import analyze_qr_and_upi
from app.detectors.regional_ai_service import SUPPORTED_LANGUAGES, analyze_regional_text
from app.detectors.scam_chat_detector import analyze_scam_conversation, extract_urls_from_text
from app.detectors.student_shield import analyze_student_opportunity


MODALITY_WEIGHTS = {
    "text": 0.25,
    "image": 0.22,
    "audio": 0.22,
    "video": 0.25,
    "url": 0.30,
}

STUDENT_HINT_RE = re.compile(
    r"\b(internship|placement|scholarship|admission|campus\s+hire|training\s+fee|registration\s+fee|recruiter|stipend|offer\s+letter)\b",
    re.IGNORECASE,
)


def run_multimodal_analysis(
    text: Optional[str] = None,
    url: Optional[str] = None,
    image_bytes: Optional[bytes] = None,
    image_filename: Optional[str] = None,
    audio_bytes: Optional[bytes] = None,
    audio_filename: Optional[str] = None,
    video_bytes: Optional[bytes] = None,
    video_filename: Optional[str] = None,
    language: str = "en",
    context_mode: str = "general",
    brand_name: Optional[str] = None,
    student_category: str = "Internships",
) -> Dict[str, Any]:
    input_types: List[str] = []
    detector_results: Dict[str, Any] = {}
    modality_scores: Dict[str, float] = {}
    modality_confidences: List[float] = []
    evidence_items: List[Dict[str, Any]] = []
    unverified_items: List[str] = []
    limitations: List[str] = []
    highlighted_spans: List[Dict[str, Any]] = []
    shap_explanations: List[Dict[str, Any]] = []
    discovered_urls: List[str] = []
    seen_evidence_keys = set()

    def _add_evidence(mod: str, indicator: str, detail: str, severity: str) -> None:
        key = (indicator.lower().strip()[:80], detail.lower().strip()[:80])
        if key not in seen_evidence_keys:
            seen_evidence_keys.add(key)
            evidence_items.append({
                "source_modality": mod,
                "indicator": indicator,
                "detail": detail,
                "severity": severity,
            })

    if url and url.strip():
        discovered_urls.append(url.strip())

    # 1. Image / Screenshot Modality (Document OCR + Deepfake Image Forensics + QR/UPI Decoder)
    ocr_text = ""
    if image_bytes:
        input_types.append("image")
        doc_res = analyze_document_image(
            image_bytes,
            filename=image_filename or "uploaded_image.png",
            doc_type="payment" if context_mode == "document" else "auto",
        )
        img_df_res = analyze_deepfake_image(image_bytes, filename=image_filename or "uploaded_image.png")
        qr_res = analyze_qr_and_upi(image_bytes=image_bytes, filename=image_filename or "uploaded_image.png")

        img_sub_scores: List[float] = []
        if doc_res.get("success"):
            ocr_text = doc_res.get("ocr", {}).get("text", "")
            detector_results["image_forensics"] = doc_res
            img_sub_scores.append(float(doc_res["risk_score"]))
            modality_confidences.append(float(doc_res["detection_confidence"]))
            limitations.extend(doc_res.get("limitations", []))
            for ind in doc_res.get("indicators", []):
                _add_evidence("document_forensics", ind["indicator"], ind["detail"], ind["severity"])
            if ocr_text:
                for u in extract_urls_from_text(ocr_text):
                    if u not in discovered_urls:
                        discovered_urls.append(u)
            elif not qr_res.get("success"):
                unverified_items.append("No readable text or QR code could be extracted from the uploaded image.")

        if img_df_res.get("success"):
            detector_results["deepfake_image"] = img_df_res
            img_sub_scores.append(float(img_df_res["risk_score"]))
            modality_confidences.append(float(img_df_res["model_confidence"]))
            if img_df_res.get("shap_explanation", {}).get("shap_supported"):
                shap_explanations.append(img_df_res["shap_explanation"])
            for ind in img_df_res.get("indicators", []):
                _add_evidence("deepfake_image", ind["indicator"], ind["detail"], ind["severity"])

        if qr_res.get("success"):
            detector_results["qr_upi"] = qr_res
            img_sub_scores.append(float(qr_res["risk_score"]))
            modality_confidences.append(float(qr_res["detection_confidence"]))
            for ind in qr_res.get("indicators", []):
                _add_evidence("qr_upi", ind["indicator"], ind["detail"], ind["severity"])
            if qr_res.get("url_analysis") and qr_res["url_analysis"].get("success"):
                u = qr_res["url_analysis"]["url"]
                if u not in discovered_urls:
                    discovered_urls.append(u)

        if img_sub_scores:
            modality_scores["image"] = round(max(img_sub_scores), 1)

    # 2. Video Modality (Deepfake Video + Frame Extraction + Embedded Audio Track)
    if video_bytes:
        input_types.append("video")
        vid_res = analyze_deepfake_video(video_bytes, filename=video_filename or "uploaded_video.mp4")
        if vid_res.get("success"):
            detector_results["deepfake_video"] = vid_res
            modality_scores["video"] = float(vid_res["risk_score"])
            modality_confidences.append(float(vid_res["model_confidence"]))
            limitations.extend(vid_res.get("limitations", []))
            if vid_res.get("shap_explanation", {}).get("shap_supported"):
                shap_explanations.append(vid_res["shap_explanation"])
            for ind in vid_res.get("indicators", []):
                _add_evidence("deepfake_video", ind["indicator"], ind["detail"], ind["severity"])
            # Propagate video's audio analysis cleanly if user didn't upload separate audio
            emb_aud = vid_res.get("audio_video_sync", {}).get("audio_analysis")
            if not audio_bytes and emb_aud and emb_aud.get("success"):
                detector_results["video_audio_track"] = emb_aud
                if emb_aud.get("shap_explanation", {}).get("shap_supported"):
                    shap_explanations.append(emb_aud["shap_explanation"])
        else:
            unverified_items.append(f"Video analysis skipped: {vid_res.get('error')}")

    # 3. Audio Modality
    transcript_text = ""
    if audio_bytes:
        input_types.append("audio")
        audio_res = analyze_audio_forensics(
            audio_bytes,
            filename=audio_filename or "uploaded_audio.wav",
            language=language,
        )
        if audio_res.get("success"):
            transcript_text = audio_res.get("transcription", {}).get("transcript", "")
            detector_results["audio_forensics"] = audio_res
            modality_scores["audio"] = float(audio_res["combined_risk_score"])
            modality_confidences.append(float(audio_res["model_confidence"]))
            limitations.extend(audio_res.get("limitations", []))
            if audio_res.get("shap_explanation", {}).get("shap_supported"):
                shap_explanations.append(audio_res["shap_explanation"])
            for ind in audio_res.get("synthetic_indicators", []):
                _add_evidence("audio", ind["indicator"], ind["detail"], ind["severity"])
            imp = audio_res.get("voice_impersonation", {})
            if imp.get("warning_triggered"):
                _add_evidence("audio_transcript", imp.get("warning_type", "Voice Impersonation"), imp.get("identity_warning", ""), "HIGH")
            if transcript_text:
                for u in extract_urls_from_text(transcript_text):
                    if u not in discovered_urls:
                        discovered_urls.append(u)
            else:
                unverified_items.append(
                    audio_res.get("transcription", {}).get("stt_note") or "Audio speech transcript was unavailable."
                )
        else:
            unverified_items.append(f"Audio analysis skipped: {audio_res.get('error')}")

    # 4. Text / Combined Extracted Text Modality
    raw_user_text = (text or "").strip()
    if raw_user_text:
        input_types.append("text")
        for u in extract_urls_from_text(raw_user_text):
            if u not in discovered_urls:
                discovered_urls.append(u)
        if raw_user_text.lower().startswith("upi://"):
            qr_text_res = analyze_qr_and_upi(payload_text=raw_user_text)
            if qr_text_res.get("success"):
                detector_results["qr_upi"] = qr_text_res
                modality_confidences.append(float(qr_text_res["detection_confidence"]))
                for ind in qr_text_res.get("indicators", []):
                    _add_evidence("qr_upi", ind["indicator"], ind["detail"], ind["severity"])

    combined_text = "\n".join(p for p in [raw_user_text, ocr_text, transcript_text] if p and p.strip()).strip()

    if combined_text:
        scam_res = analyze_scam_conversation(combined_text)
        fake_news_res = analyze_fake_news(combined_text, check_external=(context_mode == "fake_news"))
        fact_res = run_fact_check(combined_text, external_lookup=(context_mode in ("fake_news", "fact_check"))) if (
            context_mode in ("fake_news", "fact_check") or len(combined_text) >= 40
        ) else None
        student_res = analyze_student_opportunity(
            category=student_category,
            text=combined_text,
            website_url=discovered_urls[0] if discovered_urls else None,
        ) if (context_mode == "student" or STUDENT_HINT_RE.search(combined_text)) else None
        regional_res = analyze_regional_text(combined_text, target_language=language) if (
            language != "en" or any(ord(c) > 127 for c in combined_text)
        ) else None

        text_scores: List[float] = []

        if scam_res.get("success"):
            detector_results["scam_conversation"] = scam_res
            text_scores.append(float(scam_res["risk_score"]))
            modality_confidences.append(float(scam_res["detection_confidence"]))
            for msg in scam_res.get("messages", []):
                if msg["status"] in ("suspicious", "caution"):
                    highlighted_spans.append({
                        "source": "chat_or_ocr",
                        "text": msg["text"],
                        "severity": "HIGH" if msg["status"] == "suspicious" else "MEDIUM",
                        "reasons": msg["tags"],
                    })
            for ind in scam_res.get("indicators", []):
                _add_evidence("text", ind["indicator"], ind["detail"], "HIGH" if ind.get("weight", 0) >= 25 else "MEDIUM")

        if fake_news_res.get("success"):
            detector_results["fake_news"] = fake_news_res
            text_scores.append(float(fake_news_res["risk_score"]) * 0.92)
            if fake_news_res.get("shap_explanation", {}).get("shap_supported"):
                shap_explanations.append(fake_news_res["shap_explanation"])
            if fake_news_res["risk_score"] >= 38:
                for hs in fake_news_res.get("highlighted_sentences", []):
                    if hs.get("flagged"):
                        highlighted_spans.append({
                            "source": "news_or_claim",
                            "text": hs["sentence"],
                            "severity": hs["severity"],
                            "reasons": hs["reasons"],
                        })
                for ind in fake_news_res.get("indicators", []):
                    _add_evidence("fake_news_nlp", ind["indicator"], ind["detail"], "MEDIUM")

        if fact_res and fact_res.get("success"):
            detector_results["fact_checker"] = fact_res
            text_scores.append(float(fact_res["risk_score"]) * 0.90)
            if fact_res["overall_verdict"] in ("Contradicted by available evidence", "Outdated information"):
                _add_evidence("fact_checker", f"Fact Check: {fact_res['overall_verdict']}", fact_res["claims_analyzed"][0]["explanation"], "HIGH")

        if student_res and student_res.get("success"):
            detector_results["student_shield"] = student_res
            text_scores.append(float(student_res["risk_score"]))
            for ind in student_res.get("indicators", []):
                _add_evidence("student_shield", ind["indicator"], ind["detail"], ind["severity"])

        if regional_res and regional_res.get("success"):
            detector_results["regional_ai"] = regional_res
            text_scores.append(float(regional_res["risk_score"]))

        if "qr_upi" in detector_results and raw_user_text.lower().startswith("upi://"):
            text_scores.append(float(detector_results["qr_upi"]["risk_score"]))

        modality_scores["text"] = round(max(text_scores) if text_scores else 0.0, 1)

    # 5. URL & BrandGuard Modality (deduplicated per domain)
    if discovered_urls:
        if "url" not in input_types:
            input_types.append("url")
        url_results = []
        max_url_score = 0.0
        for u in discovered_urls[:4]:
            ures = analyze_url(u, check_network=True)
            if ures.get("success"):
                url_results.append(ures)
                max_url_score = max(max_url_score, float(ures["risk_score"]))
                modality_confidences.append(float(ures["detection_confidence"]))
                if ures.get("shap_explanation", {}).get("shap_supported"):
                    shap_explanations.append(ures["shap_explanation"])
                for ind in ures.get("indicators", []):
                    _add_evidence("url", f"[{ures['domain_info']['registered_domain']}] {ind['indicator']}", ind["detail"], ind["severity"])
                if ures["domain_info"].get("tls_valid") is None:
                    unverified_items.append(
                        f"Live TLS/redirect check for '{ures['domain_info']['registered_domain']}' was unavailable or blocked."
                    )

        brand_res = analyze_brand_impersonation(
            url=discovered_urls[0],
            brand_name=brand_name,
            message_text=combined_text[:600] if combined_text else None,
        )
        if brand_res.get("success"):
            detector_results["brand_guard"] = brand_res
            # Use max rather than sum to avoid double-counting URL phishing + brand impersonation
            max_url_score = max(max_url_score, float(brand_res["risk_score"]))
            if not brand_res.get("affiliation_verified") and brand_res["risk_score"] >= 45:
                _add_evidence(
                    "brand_guard",
                    f"Brand Impersonation Check: {brand_res['suspected_brand']}",
                    f"Analyzed host did not match verified official domains ({', '.join(brand_res.get('official_domains', [])) or 'N/A'}).",
                    brand_res["risk_level"],
                )

        if url_results or "brand_guard" in detector_results:
            detector_results["url_scans"] = url_results
            modality_scores["url"] = round(max_url_score, 1)

    if not input_types:
        return {
            "success": False,
            "error": "No analyzable content provided. Submit text, a URL, an image, audio, or a video clip.",
        }

    # 6. Non-double-counting Weighted Cross-Modal Risk Fusion
    active_weights = {m: MODALITY_WEIGHTS[m] for m in modality_scores if m in MODALITY_WEIGHTS}
    total_w = sum(active_weights.values()) or 1.0
    weighted_base = sum(modality_scores[m] * active_weights[m] for m in modality_scores) / total_w

    flagged_modalities = [m for m, s in modality_scores.items() if s >= 45.0]
    corroboration_bonus = 14.0 if len(flagged_modalities) >= 3 else (7.0 if len(flagged_modalities) == 2 else 0.0)

    peak_score = max(modality_scores.values()) if modality_scores else 0.0
    combined_risk = min(99.0, weighted_base + corroboration_bonus)
    if peak_score >= 80.0:
        combined_risk = max(combined_risk, peak_score * 0.90)
    elif peak_score >= 55.0:
        combined_risk = max(combined_risk, peak_score * 0.85)
    combined_risk = round(combined_risk, 1)

    if combined_risk >= 78:
        risk_level = "CRITICAL"
    elif combined_risk >= 52:
        risk_level = "HIGH"
    elif combined_risk >= 26:
        risk_level = "MEDIUM"
    else:
        risk_level = "LOW"

    threat_category = _derive_threat_category(detector_results, combined_risk)
    avg_confidence = round(sum(modality_confidences) / len(modality_confidences), 1) if modality_confidences else 55.0

    recommendations = _build_unified_recommendations(detector_results, combined_risk)
    unique_limitations = list(dict.fromkeys([
        *limitations,
        "Detection Confidence reflects signal clarity and modality coverage, NOT mathematical certainty of fraud.",
        "Missing or unsubmitted modalities are excluded from averaging and are NEVER treated as safe (0).",
    ]))

    if not unverified_items:
        unverified_items.append("Real-world identity of caller/recruiter/sender and bank settlement state cannot be confirmed without independent verification.")

    summary = (
        f"Analyzed {len(input_types)} modality stream(s) ({', '.join(input_types).upper()}). "
        f"Unified Risk: {risk_level} ({combined_risk}/100) — {threat_category}. "
        f"Identified {len(evidence_items)} distinct evidence indicator(s) across {len(flagged_modalities)} elevated modality stream(s)."
    )

    localized_guidance = None
    if language in SUPPORTED_LANGUAGES and language != "en":
        reg_pack = analyze_regional_text(combined_text or threat_category, target_language=language)
        if reg_pack.get("success"):
            localized_guidance = {
                "language": language,
                "language_name": SUPPORTED_LANGUAGES[language]["name"],
                "warning": reg_pack["localized_warning"],
                "voice_guidance": reg_pack["voice_guidance_script"],
            }

    return {
        "success": True,
        "input_types": input_types,
        "language": language,
        "threat_category": threat_category,
        "risk_level": risk_level,
        "risk_score": combined_risk,
        "detection_confidence": avg_confidence,
        "summary": summary,
        "modality_scores": modality_scores,
        "scoring_methodology": {
            "formula": "Active-modality weighted fusion + deduplicated corroboration bonus + peak critical floor",
            "active_weights": active_weights,
            "corroboration_bonus": corroboration_bonus,
            "flagged_modalities": flagged_modalities,
            "missing_modalities_policy": "Excluded from denominator (never treated as safe=0).",
        },
        "detector_results": detector_results,
        "explainable_ai": {
            "what_was_detected": threat_category,
            "indicators_count": len(evidence_items),
            "evidence_items": evidence_items,
            "highlighted_spans": highlighted_spans,
            "could_not_be_verified": list(dict.fromkeys(unverified_items)),
            "model_limitations": unique_limitations,
            "confidence_vs_probability_note": (
                f"Detection Confidence ({avg_confidence}%) measures extracted signal coverage; "
                f"Risk Score ({combined_risk}/100) reflects aggregated threat indicator strength."
            ),
            "recommended_actions": recommendations,
            "shap_explanations": shap_explanations,
        },
        "localized_guidance": localized_guidance,
    }


def _derive_threat_category(results: Dict[str, Any], combined_risk: float) -> str:
    if combined_risk < 26:
        return "No Strong Threat Indicators Detected"

    candidates = []
    if "qr_upi" in results and results["qr_upi"]["risk_score"] >= 40:
        candidates.append((results["qr_upi"]["risk_score"], f"QR / UPI Risk ({results['qr_upi']['payload_type']})"))
    if "student_shield" in results and results["student_shield"]["risk_score"] >= 40:
        candidates.append((results["student_shield"]["risk_score"], results["student_shield"]["verdict"]))
    if "brand_guard" in results and not results["brand_guard"].get("affiliation_verified") and results["brand_guard"]["risk_score"] >= 45:
        candidates.append((results["brand_guard"]["risk_score"], f"Brand Impersonation ({results['brand_guard']['suspected_brand']})"))
    if "url_scans" in results and results["url_scans"]:
        top_url = max(results["url_scans"], key=lambda x: x["risk_score"])
        if top_url["risk_score"] >= 45:
            candidates.append((top_url["risk_score"], top_url["threat_category"]))
    if "scam_conversation" in results and results["scam_conversation"]["risk_score"] >= 35:
        candidates.append((results["scam_conversation"]["risk_score"], results["scam_conversation"]["scam_category"]))
    if "deepfake_video" in results and results["deepfake_video"]["risk_score"] >= 45:
        candidates.append((results["deepfake_video"]["risk_score"], results["deepfake_video"]["verdict"]))
    if "deepfake_image" in results and results["deepfake_image"]["risk_score"] >= 45:
        candidates.append((results["deepfake_image"]["risk_score"], results["deepfake_image"]["verdict"]))
    if "audio_forensics" in results and results["audio_forensics"]["combined_risk_score"] >= 45:
        imp = results["audio_forensics"].get("voice_impersonation", {})
        label = imp.get("warning_type") if imp.get("warning_triggered") else results["audio_forensics"]["classification"]
        candidates.append((results["audio_forensics"]["combined_risk_score"], label))
    if "fact_checker" in results and results["fact_checker"]["risk_score"] >= 45:
        candidates.append((results["fact_checker"]["risk_score"], f"Fact Check ({results['fact_checker']['overall_verdict']})"))
    elif "fake_news" in results and results["fake_news"]["risk_score"] >= 45:
        candidates.append((results["fake_news"]["risk_score"], f"Misinformation ({results['fake_news']['verdict']})"))

    if not candidates:
        return "Suspicious Multi-Signal Activity"
    # Deduplicate same label
    unique = []
    seen = set()
    for sc, lb in sorted(candidates, key=lambda x: x[0], reverse=True):
        if lb not in seen:
            seen.add(lb)
            unique.append((sc, lb))
    if len(unique) >= 2:
        return f"Multi-Vector Threat ({unique[0][1]} + {unique[1][1]})"
    return unique[0][1]


def _build_unified_recommendations(results: Dict[str, Any], combined_risk: float) -> List[str]:
    recs: List[str] = []
    if combined_risk >= 50:
        recs.append("STOP: Do not transfer funds, scan payment QR codes, or share any OTP/PIN/CVV.")
    if "qr_upi" in results and results["qr_upi"]["risk_score"] >= 35:
        recs.append("Remember: You never scan a QR code or enter a UPI PIN to RECEIVE money or cashback.")
    if "student_shield" in results and results["student_shield"]["risk_score"] >= 35:
        recs.append("Do not pay upfront internship registration or laptop/security deposits; verify offers on official company/university portals.")
    if "url_scans" in results and any(u["risk_score"] >= 35 for u in results["url_scans"]):
        recs.append("Do not open or enter credentials into the flagged link; access services directly through verified apps.")
    if "audio_forensics" in results:
        recs.append("Verify the caller's identity by hanging up and calling back on an independently known phone number.")
    if "deepfake_video" in results or "deepfake_image" in results:
        recs.append("Confirm suspicious photos/videos via reverse search and independent primary news sources before acting.")
    if "image_forensics" in results and results["image_forensics"]["risk_score"] >= 35:
        recs.append("Verify any payment receipt directly inside your official bank/UPI app statement using the 12-digit UTR.")
    if combined_risk >= 65:
        recs.append("Report cyber fraud attempts in India at cybercrime.gov.in or dial the National Cyber Crime Helpline: 1930.")
    if not recs:
        recs.append("No high-risk signals found, yet remain cautious with unsolicited links, urgent requests, or unknown senders.")
    return list(dict.fromkeys(recs))
