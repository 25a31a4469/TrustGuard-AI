from pathlib import Path
from typing import List, Optional
from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.config import settings
from app.database import get_db
from app.detectors.audio_service import analyze_audio_forensics, decode_audio_bytes, transcribe_samples
from app.detectors.brand_guard import analyze_brand_impersonation
from app.detectors.deepfake_image_detector import analyze_deepfake_image
from app.detectors.deepfake_video_detector import analyze_deepfake_video
from app.detectors.document_verifier import analyze_document_image
from app.detectors.fact_checker import run_fact_check
from app.detectors.fake_news_detector import analyze_fake_news
from app.detectors.multimodal_engine import run_multimodal_analysis
from app.detectors.ocr_service import extract_text_from_image_bytes
from app.detectors.phishing_detector import analyze_url
from app.detectors.qr_upi_scanner import analyze_qr_and_upi
from app.detectors.regional_ai_service import analyze_regional_text
from app.detectors.scam_assistant import run_scam_assistant
from app.detectors.scam_chat_detector import analyze_scam_conversation
from app.detectors.student_shield import analyze_student_opportunity
from app.models.db_models import User
from app.services.auth_service import get_optional_user
from app.services.localization_service import localize_scan_result
from app.services.scan_persistence import save_scan_and_alert

router = APIRouter(prefix="/api/scan", tags=["Threat Scanners"])


async def _validate_and_read(
    file: UploadFile,
    allowed_exts: tuple[str, ...],
    kind: str,
    max_bytes: Optional[int] = None,
) -> bytes:
    ext = Path(file.filename or "").suffix.lower()
    if not ext and file.content_type:
        ct_map = {
            "image/png": ".png",
            "image/jpeg": ".jpg",
            "image/jpg": ".jpg",
            "image/webp": ".webp",
            "application/pdf": ".pdf",
            "audio/wav": ".wav",
            "audio/mpeg": ".mp3",
            "audio/mp4": ".m4a",
            "audio/ogg": ".ogg",
            "audio/webm": ".webm",
            "video/mp4": ".mp4",
            "video/quicktime": ".mov",
            "video/webm": ".webm",
        }
        ext = ct_map.get(file.content_type.lower().split(";")[0].strip(), "")
    if ext not in allowed_exts:
        raise HTTPException(
            status_code=400,
            detail=f"Unsupported {kind} file type '{ext}'. Allowed: {', '.join(allowed_exts)}",
        )
    content = await file.read()
    if not content:
        raise HTTPException(status_code=400, detail=f"Uploaded {kind} file is empty.")
    limit = max_bytes or settings.MAX_UPLOAD_BYTES
    if len(content) > limit:
        raise HTTPException(
            status_code=413,
            detail=f"{kind.title()} file exceeds the {limit // (1024*1024)} MB security limit.",
        )
    return content


def _risk_level_from_score(score: float) -> str:
    if score >= 75:
        return "CRITICAL"
    if score >= 50:
        return "HIGH"
    if score >= 26:
        return "MEDIUM"
    return "LOW"


def _serialize_scan(rec) -> dict:
    return {
        "id": rec.id,
        "primary_module": rec.primary_module,
        "input_types": rec.input_types,
        "language": rec.language,
        "threat_category": rec.threat_category,
        "risk_level": rec.risk_level,
        "risk_score": rec.risk_score,
        "detection_confidence": rec.detection_confidence,
        "summary": rec.summary,
        "input_preview": rec.input_preview,
        "created_at": rec.created_at.isoformat() if rec.created_at else None,
        "result": rec.result_json,
    }


@router.post("/multimodal")
async def scan_multimodal(
    text: Optional[str] = Form(default=None),
    url: Optional[str] = Form(default=None),
    language: str = Form(default="en"),
    context_mode: str = Form(default="general"),
    brand_name: Optional[str] = Form(default=None),
    student_category: str = Form(default="Internships"),
    image: Optional[UploadFile] = File(default=None),
    audio: Optional[UploadFile] = File(default=None),
    video: Optional[UploadFile] = File(default=None),
    db: Session = Depends(get_db),
    current_user: Optional[User] = Depends(get_optional_user),
):
    img_bytes = await _validate_and_read(image, settings.ALLOWED_IMAGE_EXTENSIONS, "image") if image and image.filename else None
    aud_bytes = await _validate_and_read(audio, settings.ALLOWED_AUDIO_EXTENSIONS, "audio") if audio and audio.filename else None
    vid_bytes = await _validate_and_read(video, settings.ALLOWED_VIDEO_EXTENSIONS, "video", max_bytes=settings.MAX_VIDEO_BYTES) if video and video.filename else None

    result = run_multimodal_analysis(
        text=text,
        url=url,
        image_bytes=img_bytes,
        image_filename=image.filename if image else None,
        audio_bytes=aud_bytes,
        audio_filename=audio.filename if audio else None,
        video_bytes=vid_bytes,
        video_filename=video.filename if video else None,
        language=language,
        context_mode=context_mode,
        brand_name=brand_name,
        student_category=student_category,
    )
    if not result.get("success"):
        raise HTTPException(status_code=400, detail=result.get("error", "Multimodal analysis failed."))

    preview = (text or url or (image.filename if image else "") or (audio.filename if audio else "") or (video.filename if video else ""))[:240]
    loc_summary, loc_cat, loc_res = localize_scan_result(
        result["summary"], result["threat_category"], result, language
    )
    rec = save_scan_and_alert(
        db,
        user=current_user,
        primary_module="multimodal",
        input_types=result["input_types"],
        language=language,
        threat_category=loc_cat,
        risk_level=result["risk_level"],
        risk_score=result["risk_score"],
        detection_confidence=result["detection_confidence"],
        summary=loc_summary,
        input_preview=preview,
        result_json=loc_res,
    )
    return _serialize_scan(rec)


@router.post("/fake-news")
async def scan_fake_news(
    headline: Optional[str] = Form(default=None),
    text: Optional[str] = Form(default=None),
    language: str = Form(default="en"),
    check_external: bool = Form(default=True),
    image: Optional[UploadFile] = File(default=None),
    db: Session = Depends(get_db),
    current_user: Optional[User] = Depends(get_optional_user),
):
    ocr_info = None
    submitted_body = (text or "").strip()
    combined_text = submitted_body
    input_types = []
    if combined_text or (headline and headline.strip()):
        input_types.append("text")

    if image and image.filename:
        img_bytes = await _validate_and_read(image, settings.ALLOWED_DOCUMENT_EXTENSIONS, "document")
        ocr_info = extract_text_from_image_bytes(img_bytes, filename=image.filename)
        input_types.append("document" if image.filename.lower().endswith(".pdf") else "image")
        ocr_clean_or_raw = (ocr_info.get("cleaned_text") or ocr_info.get("text") or "").strip()
        if ocr_clean_or_raw:
            combined_text = f"{combined_text}\n{ocr_clean_or_raw}".strip()

    if not combined_text and not (headline and headline.strip()):
        if ocr_info is not None:
            detail_msg = ocr_info.get("error") or (
                f"No readable news text was extracted from '{image.filename}'. "
                "Please upload a clearer screenshot containing readable text or paste the headline manually."
            )
            raise HTTPException(status_code=400, detail=detail_msg)
        raise HTTPException(status_code=400, detail="Provide a news headline/text or upload a news screenshot.")

    res = analyze_fake_news(
        combined_text or (headline or ""),
        headline=headline,
        check_external=check_external,
        ocr_info=ocr_info,
        submitted_text=submitted_body,
        language=language,
    )
    if not res.get("success"):
        raise HTTPException(status_code=400, detail=res.get("error", "Fake news analysis failed."))

    if ocr_info:
        res["ocr"] = ocr_info
    res["explainable_ai"] = {
        "what_was_detected": f"Multi-Stage News & Security Verification: {res['verdict']} ({res.get('risk_band', '')})",
        "evidence_items": [
            {
                "source_modality": "security_gate" if i.get("category") != "nlp_manipulation" else "fake_news_nlp",
                "indicator": i["indicator"],
                "detail": i["detail"],
                "severity": i.get("severity", "MEDIUM"),
            }
            for i in res.get("indicators", [])
        ],
        "highlighted_spans": [
            {"source": "news_sentence", "text": s["sentence"], "severity": s["severity"], "reasons": s["reasons"]}
            for s in res.get("highlighted_sentences", []) if s.get("flagged")
        ],
        "could_not_be_verified": [
            res.get("source_context", {}).get("note", "Live primary source verification requires manual check.")
        ],
        "model_limitations": res.get("limitations", []),
        "confidence_vs_probability_note": (
            f"Detection Confidence ({res['detection_confidence']}%) reflects extracted signal clarity; "
            f"Final Risk Score ({res['risk_score']}/100, {res.get('risk_band', 'Evaluated')}) fuses Stage 1 NLP "
            f"({res.get('misinformation_risk_score', 0)}/100) and Stage 2 Malicious Security ({res.get('malicious_risk_score', 0)}/100)."
        ),
        "recommended_actions": res.get("recommendations", []),
        "shap_explanations": [res["shap_explanation"]] if res.get("shap_explanation", {}).get("shap_supported") else [],
    }

    risk_level = _risk_level_from_score(res["risk_score"])
    loc_summary, loc_cat, loc_res = localize_scan_result(
        res["explanation"], f"News Check: {res['verdict']}", res, language
    )
    rec = save_scan_and_alert(
        db,
        user=current_user,
        primary_module="fake_news",
        input_types=input_types or ["text"],
        language=language,
        threat_category=loc_cat,
        risk_level=risk_level,
        risk_score=res["risk_score"],
        detection_confidence=res["detection_confidence"],
        summary=loc_summary,
        input_preview=(headline or combined_text)[:240],
        result_json=loc_res,
    )
    return _serialize_scan(rec)


@router.post("/deepfake-audio")
async def scan_deepfake_audio(
    audio: UploadFile = File(...),
    language: str = Form(default="en"),
    transcript_override: Optional[str] = Form(default=None),
    db: Session = Depends(get_db),
    current_user: Optional[User] = Depends(get_optional_user),
):
    aud_bytes = await _validate_and_read(audio, settings.ALLOWED_AUDIO_EXTENSIONS, "audio")
    res = analyze_audio_forensics(
        aud_bytes,
        filename=audio.filename or "audio.wav",
        language=language,
        transcript_override=transcript_override,
    )
    if not res.get("success"):
        raise HTTPException(status_code=400, detail=res.get("error", "Audio forensic analysis failed."))

    imp = res.get("voice_impersonation", {})
    evidence_items = [
        {"source_modality": "audio", "indicator": i["indicator"], "detail": i["detail"], "severity": i["severity"]}
        for i in res.get("synthetic_indicators", [])
    ]
    if imp.get("warning_triggered"):
        evidence_items.append({
            "source_modality": "voice_impersonation",
            "indicator": imp.get("warning_type"),
            "detail": imp.get("identity_warning"),
            "severity": "HIGH",
        })

    res["explainable_ai"] = {
        "what_was_detected": f"Audio Forensics: {res['classification']}",
        "evidence_items": evidence_items,
        "highlighted_spans": [],
        "could_not_be_verified": [
            "Speaker identity cannot be verified from acoustic voice traits alone.",
            res.get("transcription", {}).get("stt_note", ""),
        ],
        "model_limitations": res.get("limitations", []),
        "confidence_vs_probability_note": (
            f"Model Confidence ({res['model_confidence']}%) reflects audio duration/signal clarity; "
            f"Risk Score ({res['combined_risk_score']}/100) reflects acoustic + impersonation cues."
        ),
        "recommended_actions": [imp.get("recommended_action", "Verify caller via an independently known phone number.")],
        "shap_explanations": [res["shap_explanation"]] if res.get("shap_explanation", {}).get("shap_supported") else [],
    }

    risk_level = _risk_level_from_score(res["combined_risk_score"])
    threat_cat = imp["warning_type"] if imp.get("warning_triggered") else res["classification"]
    loc_summary, loc_cat, loc_res = localize_scan_result(res["explanation"], threat_cat, res, language)
    rec = save_scan_and_alert(
        db,
        user=current_user,
        primary_module="deepfake_audio",
        input_types=["audio"],
        language=language,
        threat_category=loc_cat,
        risk_level=risk_level,
        risk_score=res["combined_risk_score"],
        detection_confidence=res["model_confidence"],
        summary=loc_summary,
        input_preview=f"Audio: {audio.filename} ({res['duration_sec']}s)",
        result_json=loc_res,
    )
    return _serialize_scan(rec)


class PhishingRequest(BaseModel):
    url: str
    check_network: bool = True
    language: str = "en"


@router.post("/phishing")
def scan_phishing(
    payload: PhishingRequest,
    db: Session = Depends(get_db),
    current_user: Optional[User] = Depends(get_optional_user),
):
    res = analyze_url(payload.url, check_network=payload.check_network)
    if not res.get("success"):
        raise HTTPException(status_code=400, detail=res.get("error", "URL analysis failed."))

    res["explainable_ai"] = {
        "what_was_detected": res["threat_category"],
        "evidence_items": [
            {"source_modality": "url", "indicator": i["indicator"], "detail": i["detail"], "severity": i["severity"]}
            for i in res.get("indicators", [])
        ],
        "highlighted_spans": [],
        "could_not_be_verified": [res["domain_info"].get("network_note", "")],
        "model_limitations": res.get("limitations", []),
        "confidence_vs_probability_note": (
            f"Detection Confidence ({res['detection_confidence']}%) vs Risk Score ({res['risk_score']}/100)."
        ),
        "recommended_actions": res.get("recommendations", []),
        "shap_explanations": [res["shap_explanation"]] if res.get("shap_explanation", {}).get("shap_supported") else [],
    }

    raw_summary = f"URL '{res['domain_info']['registered_domain']}' scored {res['risk_score']}/100 ({res['risk_level']})."
    loc_summary, loc_cat, loc_res = localize_scan_result(
        raw_summary, res["threat_category"], res, payload.language
    )
    rec = save_scan_and_alert(
        db,
        user=current_user,
        primary_module="phishing",
        input_types=["url"],
        language=payload.language,
        threat_category=loc_cat,
        risk_level=res["risk_level"],
        risk_score=res["risk_score"],
        detection_confidence=res["detection_confidence"],
        summary=loc_summary,
        input_preview=payload.url[:240],
        result_json=loc_res,
    )
    return _serialize_scan(rec)


@router.post("/scam-chat")
async def scan_scam_chat(
    text: Optional[str] = Form(default=None),
    language: str = Form(default="en"),
    image: Optional[UploadFile] = File(default=None),
    db: Session = Depends(get_db),
    current_user: Optional[User] = Depends(get_optional_user),
):
    combined_text = (text or "").strip()
    ocr_info = None
    input_types = ["text"] if combined_text else []

    if image and image.filename:
        img_bytes = await _validate_and_read(image, settings.ALLOWED_IMAGE_EXTENSIONS, "image")
        ocr_info = extract_text_from_image_bytes(img_bytes)
        input_types.append("image")
        if ocr_info.get("text"):
            combined_text = f"{combined_text}\n{ocr_info['text']}".strip()

    if not combined_text:
        raise HTTPException(status_code=400, detail="Paste chat text or upload a readable chat screenshot.")

    res = analyze_scam_conversation(combined_text)
    if not res.get("success"):
        raise HTTPException(status_code=400, detail=res.get("error", "Conversation analysis failed."))

    if ocr_info:
        res["ocr"] = ocr_info

    # Auto-scan any embedded URLs found inside the chat
    url_scans = []
    max_url_score = 0.0
    for u in res.get("embedded_urls", [])[:3]:
        us = analyze_url(u, check_network=True)
        if us.get("success"):
            url_scans.append(us)
            max_url_score = max(max_url_score, us["risk_score"])
    if url_scans:
        res["embedded_url_scans"] = url_scans
        res["risk_score"] = round(min(99.0, max(res["risk_score"], (res["risk_score"] * 0.65 + max_url_score * 0.5))), 1)
        res["risk_level"] = _risk_level_from_score(res["risk_score"])

    res["explainable_ai"] = {
        "what_was_detected": res["scam_category"],
        "evidence_items": [
            {"source_modality": "scam_chat", "indicator": i["indicator"], "detail": i["detail"], "severity": "HIGH" if i.get("weight", 0) >= 25 else "MEDIUM"}
            for i in res.get("indicators", [])
        ],
        "highlighted_spans": [
            {"source": "chat", "text": m["text"], "severity": "HIGH" if m["status"] == "suspicious" else "MEDIUM", "reasons": m["tags"]}
            for m in res.get("messages", []) if m["status"] != "safe"
        ],
        "could_not_be_verified": ["Sender phone number registration and bank account ownership cannot be verified directly."],
        "model_limitations": res.get("limitations", []),
        "confidence_vs_probability_note": f"Detection Confidence ({res['detection_confidence']}%) vs Risk Score ({res['risk_score']}/100).",
        "recommended_actions": res.get("recommendations", []),
    }

    loc_summary, loc_cat, loc_res = localize_scan_result(
        res["explanation"], res["scam_category"], res, language
    )
    rec = save_scan_and_alert(
        db,
        user=current_user,
        primary_module="scam_chat",
        input_types=input_types or ["text"],
        language=language,
        threat_category=loc_cat,
        risk_level=res["risk_level"],
        risk_score=res["risk_score"],
        detection_confidence=res["detection_confidence"],
        summary=loc_summary,
        input_preview=combined_text[:240],
        result_json=loc_res,
    )
    return _serialize_scan(rec)


@router.post("/document")
async def scan_document(
    image: UploadFile = File(...),
    doc_type: str = Form(default="auto"),
    language: str = Form(default="en"),
    db: Session = Depends(get_db),
    current_user: Optional[User] = Depends(get_optional_user),
):
    img_bytes = await _validate_and_read(image, settings.ALLOWED_DOCUMENT_EXTENSIONS, "document")
    res = analyze_document_image(img_bytes, filename=image.filename or "document.png", doc_type=doc_type)
    if not res.get("success"):
        raise HTTPException(status_code=400, detail=res.get("error", "Document forensic verification failed."))

    res["explainable_ai"] = {
        "what_was_detected": res["verdict"],
        "evidence_items": [
            {"source_modality": "document_forensics", "indicator": i["indicator"], "detail": i["detail"], "severity": i["severity"]}
            for i in res.get("indicators", [])
        ],
        "highlighted_spans": [],
        "could_not_be_verified": ["Bank settlement / real-time UTR reconciliation cannot be verified from an image alone."],
        "model_limitations": res.get("limitations", []),
        "confidence_vs_probability_note": f"Detection Confidence ({res['detection_confidence']}%) vs Tampering Risk Score ({res['risk_score']}/100).",
        "recommended_actions": res.get("recommendations", []),
    }

    raw_cat = res["extracted_fields"].get("detected_category", "Document / Payment Verification")
    loc_summary, loc_cat, loc_res = localize_scan_result(res["explanation"], raw_cat, res, language)
    rec = save_scan_and_alert(
        db,
        user=current_user,
        primary_module="document_verifier",
        input_types=["image"],
        language=language,
        threat_category=loc_cat,
        risk_level=res["risk_level"],
        risk_score=res["risk_score"],
        detection_confidence=res["detection_confidence"],
        summary=loc_summary,
        input_preview=f"Document: {image.filename}",
        result_json=loc_res,
    )
    return _serialize_scan(rec)


@router.post("/regional")
async def scan_regional(
    text: Optional[str] = Form(default=None),
    target_language: str = Form(default="te"),
    audio: Optional[UploadFile] = File(default=None),
    db: Session = Depends(get_db),
    current_user: Optional[User] = Depends(get_optional_user),
):
    combined_text = (text or "").strip()
    audio_info = None
    input_types = ["text"] if combined_text else []

    if audio and audio.filename:
        aud_bytes = await _validate_and_read(audio, settings.ALLOWED_AUDIO_EXTENSIONS, "audio")
        audio_info = analyze_audio_forensics(
            aud_bytes,
            filename=audio.filename,
            language=target_language,
            transcript_override=combined_text if combined_text else None,
        )
        input_types.append("audio")
        if audio_info.get("success"):
            stt_txt = audio_info.get("transcription", {}).get("transcript", "")
            if stt_txt and stt_txt not in combined_text:
                combined_text = f"{combined_text}\n{stt_txt}".strip()

    if not combined_text:
        raise HTTPException(
            status_code=400,
            detail="Please enter regional text/message or upload clear speech audio (or include transcript if offline).",
        )

    res = analyze_regional_text(combined_text, target_language=target_language)
    if not res.get("success"):
        raise HTTPException(status_code=400, detail=res.get("error", "Regional AI analysis failed."))

    if audio_info:
        res["audio_forensics"] = audio_info

    res["explainable_ai"] = {
        "what_was_detected": f"Regional AI ({res['detected_language_name']} -> {res['target_language_name']}): {res['scam_category']}",
        "evidence_items": [
            {"source_modality": "regional_nlp", "indicator": i["indicator"], "detail": i["detail"], "severity": "HIGH" if i.get("weight", 0) >= 22 else "MEDIUM"}
            for i in res.get("indicators", [])
        ],
        "highlighted_spans": [],
        "could_not_be_verified": ["Machine translation nuances may vary on regional slang or mixed Romanized text."],
        "model_limitations": ["Combines Unicode/Romanized regional rules with translation-backed NLP classification."],
        "confidence_vs_probability_note": f"Detection Confidence ({res['detection_confidence']}%) vs Risk Score ({res['risk_score']}/100).",
        "recommended_actions": res.get("recommendations", []),
    }

    loc_summary, loc_cat, loc_res = localize_scan_result(
        res["localized_warning"], res["scam_category"], res, target_language
    )
    rec = save_scan_and_alert(
        db,
        user=current_user,
        primary_module="regional_ai",
        input_types=input_types or ["text"],
        language=target_language,
        threat_category=loc_cat,
        risk_level=res["risk_level"],
        risk_score=res["risk_score"],
        detection_confidence=res["detection_confidence"],
        summary=loc_summary,
        input_preview=combined_text[:240],
        result_json=loc_res,
    )
    return _serialize_scan(rec)


@router.post("/deepfake-image")
async def scan_deepfake_image(
    image: UploadFile = File(...),
    language: str = Form(default="en"),
    db: Session = Depends(get_db),
    current_user: Optional[User] = Depends(get_optional_user),
):
    img_bytes = await _validate_and_read(image, settings.ALLOWED_IMAGE_EXTENSIONS, "image")
    res = analyze_deepfake_image(img_bytes, filename=image.filename or "image.png")
    if not res.get("success"):
        raise HTTPException(status_code=400, detail=res.get("error", "Deepfake image analysis failed."))

    raw_summary = f"Deepfake Image Check: {res['verdict']} ({res['risk_score']}/100)."
    loc_summary, loc_cat, loc_res = localize_scan_result(raw_summary, res["verdict"], res, language)
    rec = save_scan_and_alert(
        db,
        user=current_user,
        primary_module="deepfake_image",
        input_types=["image"],
        language=language,
        threat_category=loc_cat,
        risk_level=res["risk_level"],
        risk_score=res["risk_score"],
        detection_confidence=res["model_confidence"],
        summary=loc_summary,
        input_preview=f"Image Forensics: {image.filename}",
        result_json=loc_res,
    )
    return _serialize_scan(rec)


@router.post("/deepfake-video")
async def scan_deepfake_video(
    video: UploadFile = File(...),
    language: str = Form(default="en"),
    db: Session = Depends(get_db),
    current_user: Optional[User] = Depends(get_optional_user),
):
    vid_bytes = await _validate_and_read(
        video, settings.ALLOWED_VIDEO_EXTENSIONS, "video", max_bytes=settings.MAX_VIDEO_BYTES
    )
    res = analyze_deepfake_video(vid_bytes, filename=video.filename or "clip.mp4")
    if not res.get("success"):
        raise HTTPException(status_code=400, detail=res.get("error", "Deepfake video analysis failed."))

    # Strip heavy base64 frame thumbnails when persisting long-term JSON? Keep compact (~240px thumbnails) or trim to 8 frames (~150KB total, fine for SQLite)
    raw_summary = f"Deepfake Video Check: {res['verdict']} ({res['risk_score']}/100, {res['video_metadata']['sampled_frames_count']} frames analyzed)."
    loc_summary, loc_cat, loc_res = localize_scan_result(raw_summary, res["verdict"], res, language)
    rec = save_scan_and_alert(
        db,
        user=current_user,
        primary_module="deepfake_video",
        input_types=["video"],
        language=language,
        threat_category=loc_cat,
        risk_level=res["risk_level"],
        risk_score=res["risk_score"],
        detection_confidence=res["model_confidence"],
        summary=loc_summary,
        input_preview=f"Video Forensics: {video.filename} ({res['video_metadata']['duration_sec']}s)",
        result_json=loc_res,
    )
    return _serialize_scan(rec)


@router.post("/qr-upi")
async def scan_qr_upi(
    payload_text: Optional[str] = Form(default=None),
    language: str = Form(default="en"),
    image: Optional[UploadFile] = File(default=None),
    db: Session = Depends(get_db),
    current_user: Optional[User] = Depends(get_optional_user),
):
    img_bytes = await _validate_and_read(image, settings.ALLOWED_IMAGE_EXTENSIONS, "image") if image and image.filename else None
    res = analyze_qr_and_upi(
        image_bytes=img_bytes,
        payload_text=payload_text,
        filename=image.filename if image else None,
    )
    if not res.get("success"):
        raise HTTPException(status_code=400, detail=res.get("error", "QR/UPI decoding or analysis failed."))

    input_types = []
    if img_bytes:
        input_types.append("image")
    if payload_text and payload_text.strip():
        input_types.append("text")

    raw_cat = f"QR / UPI ({res['payload_type'].replace('_', ' ')})"
    raw_summary = f"QR/UPI Scan: {res['risk_level']} ({res['risk_score']}/100) — {res['raw_payload'][:100]}"
    loc_summary, loc_cat, loc_res = localize_scan_result(raw_summary, raw_cat, res, language)
    rec = save_scan_and_alert(
        db,
        user=current_user,
        primary_module="qr_upi",
        input_types=input_types or ["text"],
        language=language,
        threat_category=loc_cat,
        risk_level=res["risk_level"],
        risk_score=res["risk_score"],
        detection_confidence=res["detection_confidence"],
        summary=loc_summary,
        input_preview=res["raw_payload"][:240],
        result_json=loc_res,
    )
    return _serialize_scan(rec)


class FactCheckRequest(BaseModel):
    text: str
    headline: Optional[str] = None
    external_lookup: bool = True
    language: str = "en"


@router.post("/fact-check")
def scan_fact_check(
    payload: FactCheckRequest,
    db: Session = Depends(get_db),
    current_user: Optional[User] = Depends(get_optional_user),
):
    res = run_fact_check(payload.text, headline=payload.headline, external_lookup=payload.external_lookup)
    if not res.get("success"):
        raise HTTPException(status_code=400, detail=res.get("error", "Fact check failed."))

    raw_cat = f"Fact Check: {res['overall_verdict']}"
    raw_summary = f"Fact Checker Verdict: {res['overall_verdict']} ({res['risk_score']}/100 risk)."
    loc_summary, loc_cat, loc_res = localize_scan_result(raw_summary, raw_cat, res, payload.language)
    rec = save_scan_and_alert(
        db,
        user=current_user,
        primary_module="fact_checker",
        input_types=["text"],
        language=payload.language,
        threat_category=loc_cat,
        risk_level=res["risk_level"],
        risk_score=res["risk_score"],
        detection_confidence=res["detection_confidence"],
        summary=loc_summary,
        input_preview=(payload.headline or payload.text)[:240],
        result_json=loc_res,
    )
    return _serialize_scan(rec)


@router.post("/student-shield")
async def scan_student_shield(
    category: str = Form(default="Internships"),
    text: Optional[str] = Form(default=None),
    company_or_institution: Optional[str] = Form(default=None),
    recruiter_email: Optional[str] = Form(default=None),
    website_url: Optional[str] = Form(default=None),
    language: str = Form(default="en"),
    image: Optional[UploadFile] = File(default=None),
    db: Session = Depends(get_db),
    current_user: Optional[User] = Depends(get_optional_user),
):
    img_bytes = await _validate_and_read(image, settings.ALLOWED_IMAGE_EXTENSIONS, "image") if image and image.filename else None
    res = analyze_student_opportunity(
        category=category,
        text=text,
        company_or_institution=company_or_institution,
        recruiter_email=recruiter_email,
        website_url=website_url,
        image_bytes=img_bytes,
        image_filename=image.filename if image else None,
    )
    if not res.get("success"):
        raise HTTPException(status_code=400, detail=res.get("error", "Student opportunity analysis failed."))

    input_types = []
    if text or recruiter_email or company_or_institution:
        input_types.append("text")
    if website_url:
        input_types.append("url")
    if img_bytes:
        input_types.append("image")

    raw_summary = f"StudentShield AI ({res['category']}): {res['verdict']} ({res['risk_score']}/100)."
    loc_summary, loc_cat, loc_res = localize_scan_result(raw_summary, res["verdict"], res, language)
    rec = save_scan_and_alert(
        db,
        user=current_user,
        primary_module="student_shield",
        input_types=input_types or ["text"],
        language=language,
        threat_category=loc_cat,
        risk_level=res["risk_level"],
        risk_score=res["risk_score"],
        detection_confidence=res["detection_confidence"],
        summary=loc_summary,
        input_preview=(company_or_institution or text or website_url or "Offer upload")[:240],
        result_json=loc_res,
    )
    return _serialize_scan(rec)


@router.post("/brand-guard")
async def scan_brand_guard(
    url: Optional[str] = Form(default=None),
    brand_name: Optional[str] = Form(default=None),
    message_text: Optional[str] = Form(default=None),
    language: str = Form(default="en"),
    image: Optional[UploadFile] = File(default=None),
    db: Session = Depends(get_db),
    current_user: Optional[User] = Depends(get_optional_user),
):
    img_bytes = await _validate_and_read(image, settings.ALLOWED_IMAGE_EXTENSIONS, "image") if image and image.filename else None
    res = analyze_brand_impersonation(
        url=url,
        brand_name=brand_name,
        message_text=message_text,
        image_bytes=img_bytes,
        image_filename=image.filename if image else None,
    )
    if not res.get("success"):
        raise HTTPException(status_code=400, detail=res.get("error", "Brand impersonation scan failed."))

    input_types = []
    if url:
        input_types.append("url")
    if message_text or brand_name:
        input_types.append("text")
    if img_bytes:
        input_types.append("image")

    raw_cat = f"BrandGuard ({res['suspected_brand']})"
    raw_summary = f"BrandGuard AI check for {res['suspected_brand']}: {res['risk_level']} ({res['risk_score']}/100)."
    loc_summary, loc_cat, loc_res = localize_scan_result(raw_summary, raw_cat, res, language)
    rec = save_scan_and_alert(
        db,
        user=current_user,
        primary_module="brand_guard",
        input_types=input_types or ["text"],
        language=language,
        threat_category=loc_cat,
        risk_level=res["risk_level"],
        risk_score=res["risk_score"],
        detection_confidence=res["detection_confidence"],
        summary=loc_summary,
        input_preview=(url or brand_name or message_text or "Brand screenshot")[:240],
        result_json=loc_res,
    )
    return _serialize_scan(rec)


class AssistantRequest(BaseModel):
    message: str
    language: str = "en"
    history: Optional[List[dict]] = None


@router.post("/assistant")
def scam_assistant_chat(payload: AssistantRequest):
    res = run_scam_assistant(
        message=payload.message,
        language=payload.language,
        history=payload.history,
    )
    if not res.get("success"):
        raise HTTPException(status_code=400, detail=res.get("error", "Assistant request failed."))
    return res


@router.post("/transcribe")
async def transcribe_voice_input(
    audio: UploadFile = File(...),
    language: str = Form(default="en"),
):
    """Speech-to-text endpoint supporting audio upload fallback for Voice Input."""
    aud_bytes = await _validate_and_read(audio, settings.ALLOWED_AUDIO_EXTENSIONS, "audio")
    try:
        samples, sr_rate = decode_audio_bytes(aud_bytes, target_sr=16000)
        stt = transcribe_samples(samples, sr_rate=sr_rate, language=language)
        return {"success": True, **stt}
    except Exception as exc:
        raise HTTPException(status_code=400, detail=f"Unable to transcribe audio: {exc}")

