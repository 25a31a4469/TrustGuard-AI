"""
Deepfake Image Forensics & Manipulation Detector for TRUSTGUARD AI.

Capabilities:
1. CNN Face & Landmark Detection via OpenCV YuNet ONNX (`face_detection_yunet_2023mar.onnx`).
2. EXIF / PNG Chunk / C2PA / AI-generator software signature inspection.
3. JPEG Error Level Analysis (ELA) & 4x4 spatial grid block resampling variance.
4. 2D Fast Fourier Transform (FFT) frequency-domain radial energy falloff & noise residual check.
5. Trained RandomForest image-forensic classifier + live SHAP TreeExplainer attribution.

Safeguards:
- Never claims an image is definitely fake from metadata or a single heuristic alone.
- Outputs only documented verdicts:
  "Potential AI-generated image", "Possible manipulated image",
  "No strong manipulation indicators detected", or "Inconclusive".
"""

from pathlib import Path
from typing import Any, Dict, List, Optional
import io
import cv2
import numpy as np
from PIL import Image, ExifTags

from app.config import settings
from app.services.ml_trainer import model_registry
from app.services.shap_explainer import explain_tabular_model_shap


AI_GENERATOR_SIGNATURES = [
    "midjourney", "dall-e", "dalle", "stable diffusion", "stablediffusion",
    "comfyui", "automatic1111", "invokeai", "firefly", "leonardo.ai",
    "ideogram", "imagen", "bing image creator", "c2pa", "ai generated",
]

EDITING_SOFTWARE_TAGS = [
    "photoshop", "adobe", "canva", "gimp", "picsart", "snapseed", "lightroom", "pixelmator", "fotor",
]

YUNET_MODEL_PATH = settings.ML_MODELS_DIR / "face_detection_yunet_2023mar.onnx"


def detect_faces_bgr(img_bgr: np.ndarray) -> Dict[str, Any]:
    """Detect human faces & 5 facial landmarks using OpenCV YuNet ONNX."""
    h, w = img_bgr.shape[:2]
    if h < 20 or w < 20:
        return {"faces_detected": 0, "boxes": [], "detector": "skipped (tiny frame)"}

    if YUNET_MODEL_PATH.exists() and hasattr(cv2, "FaceDetectorYN"):
        try:
            scale = min(1.0, 640.0 / max(h, w))
            rw, rh = max(64, int(w * scale)), max(64, int(h * scale))
            resized = cv2.resize(img_bgr, (rw, rh)) if scale < 1.0 else img_bgr
            det = cv2.FaceDetectorYN.create(str(YUNET_MODEL_PATH), "", (rw, rh), 0.55, 0.3, 50)
            _, faces = det.detect(resized)
            boxes: List[Dict[str, Any]] = []
            if faces is not None:
                inv = 1.0 / scale
                for f in faces[:8]:
                    fx, fy, fw, fh = float(f[0] * inv), float(f[1] * inv), float(f[2] * inv), float(f[3] * inv)
                    score = float(f[-1])
                    boxes.append({
                        "x_pct": round(max(0.0, (fx / w) * 100.0), 1),
                        "y_pct": round(max(0.0, (fy / h) * 100.0), 1),
                        "w_pct": round(min(100.0, (fw / w) * 100.0), 1),
                        "h_pct": round(min(100.0, (fh / h) * 100.0), 1),
                        "confidence": round(score, 3),
                        "box_px": [int(max(0, fx)), int(max(0, fy)), int(fw), int(fh)],
                    })
            return {"faces_detected": len(boxes), "boxes": boxes, "detector": "OpenCV YuNet ONNX"}
        except Exception as exc:
            return {"faces_detected": 0, "boxes": [], "detector": f"YuNet fallback ({exc})"}

    return {"faces_detected": 0, "boxes": [], "detector": "YuNet ONNX unavailable"}


def _inspect_image_metadata(image_bytes: bytes) -> Dict[str, Any]:
    info: Dict[str, Any] = {
        "format": None,
        "resolution": None,
        "exif_count": 0,
        "ai_tags": [],
        "editing_tags": [],
        "camera_make_model": None,
        "highlights": {},
    }
    try:
        img = Image.open(io.BytesIO(image_bytes))
        info["format"] = img.format
        info["resolution"] = f"{img.width}x{img.height}"
        merged: Dict[str, str] = {
            str(k): str(v)[:300]
            for k, v in (img.info or {}).items()
            if isinstance(v, (str, int, float))
        }
        exif = img.getexif()
        if exif:
            for tag_id, val in exif.items():
                name = str(ExifTags.TAGS.get(tag_id, tag_id))
                merged[name] = str(val)[:300]

        info["exif_count"] = len(merged)
        for k in ("Software", "ProcessingSoftware", "Make", "Model", "DateTimeOriginal", "Artist", "parameters", "prompt"):
            if k in merged:
                info["highlights"][k] = merged[k]
        if "Make" in merged or "Model" in merged:
            info["camera_make_model"] = f"{merged.get('Make', '')} {merged.get('Model', '')}".strip()

        blob = " ".join(f"{k}:{v}" for k, v in merged.items()).lower()
        # Also inspect raw PNG/XMP header bytes safely for C2PA/AI markers
        raw_head = image_bytes[:65536].decode("latin-1", errors="ignore").lower()
        searchable = blob + " " + raw_head
        info["ai_tags"] = [sig for sig in AI_GENERATOR_SIGNATURES if sig in searchable]
        info["editing_tags"] = [sig for sig in EDITING_SOFTWARE_TAGS if sig in blob]
    except Exception as exc:
        info["error"] = str(exc)
    return info


def extract_image_forensic_features(img_bgr: np.ndarray) -> Dict[str, Any]:
    """Compute ELA, 2D-FFT high-frequency ratio, Laplacian noise residual, and grid anomalies."""
    h, w = img_bgr.shape[:2]
    gray = cv2.cvtColor(img_bgr, cv2.COLOR_BGR2GRAY)

    # 1. JPEG Error Level Analysis (ELA)
    ok, enc_buf = cv2.imencode(".jpg", img_bgr, [int(cv2.IMWRITE_JPEG_QUALITY), 90])
    ela_mean = 0.0
    ela_hotspot_ratio = 0.0
    sharpness_cv = 0.0
    suspicious_regions: List[Dict[str, Any]] = []

    if ok:
        recomp = cv2.imdecode(enc_buf, cv2.IMREAD_COLOR)
        diff = np.mean(cv2.absdiff(img_bgr, recomp).astype(np.float32), axis=2)
        ela_mean = float(np.mean(diff))
        ela_std = float(np.std(diff))
        thresh = max(12.0, ela_mean + 3.0 * ela_std)
        ela_hotspot_ratio = float(np.mean(diff > thresh))

        rows, cols = 4, 4
        bh, bw = max(1, h // rows), max(1, w // cols)
        block_ela: List[float] = []
        block_lap: List[float] = []
        for r in range(rows):
            for c in range(cols):
                pe = diff[r * bh : (r + 1) * bh, c * bw : (c + 1) * bw]
                pg = gray[r * bh : (r + 1) * bh, c * bw : (c + 1) * bw]
                block_ela.append(float(np.mean(pe)))
                block_lap.append(float(cv2.Laplacian(pg, cv2.CV_64F).var()))

        med_ela = float(np.median(block_ela)) if block_ela else 0.0
        std_ela = float(np.std(block_ela)) if block_ela else 0.0
        mean_lap = float(np.mean(block_lap)) if block_lap else 1.0
        sharpness_cv = float(np.std(block_lap) / (mean_lap + 1e-6))

        for idx, bm in enumerate(block_ela):
            if bm > med_ela + max(3.5, 2.0 * std_ela):
                rr, cc = divmod(idx, cols)
                suspicious_regions.append({
                    "row": rr + 1,
                    "col": cc + 1,
                    "x_pct": round((cc / cols) * 100.0, 1),
                    "y_pct": round((rr / rows) * 100.0, 1),
                    "w_pct": 25.0,
                    "h_pct": 25.0,
                    "ela_delta": round(bm - med_ela, 2),
                    "reason": "Localized recompression / splicing residual exceeds surrounding grid baseline",
                })

    # 2. 2D-FFT Radial Frequency Spectrum Analysis
    resized_gray = cv2.resize(gray, (256, 256)).astype(np.float32)
    fshift = np.fft.fftshift(np.fft.fft2(resized_gray))
    mag = np.log1p(np.abs(fshift))
    yy, xx = np.ogrid[:256, :256]
    dist = np.sqrt((yy - 128) ** 2 + (xx - 128) ** 2)
    total_energy = float(np.sum(mag)) + 1e-6
    high_freq_mask = dist >= 55.0
    fft_high_freq_ratio = float(np.sum(mag[high_freq_mask]) / total_energy)

    # 3. Noise residual (Gaussian denoised difference) & Channel residual anomaly
    blurred = cv2.GaussianBlur(gray.astype(np.float32), (5, 5), 1.0)
    noise_res = gray.astype(np.float32) - blurred
    noise_residual_std = float(np.std(noise_res))

    b_ch, g_ch, r_ch = cv2.split(img_bgr.astype(np.float32))
    r_sub, g_sub, b_sub = r_ch.ravel()[::16], g_ch.ravel()[::16], b_ch.ravel()[::16]
    if r_sub.size > 64 and np.std(r_sub) > 1e-4 and np.std(g_sub) > 1e-4 and np.std(b_sub) > 1e-4:
        corr_rg = float(np.corrcoef(r_sub, g_sub)[0, 1])
        corr_bg = float(np.corrcoef(b_sub, g_sub)[0, 1])
        channel_corr_anomaly = abs(corr_rg - corr_bg) if np.isfinite(corr_rg) and np.isfinite(corr_bg) else 0.0
    else:
        channel_corr_anomaly = 0.0

    vector = [
        round(ela_mean, 4),
        round(ela_hotspot_ratio, 5),
        round(sharpness_cv, 4),
        round(fft_high_freq_ratio, 4),
        round(noise_residual_std, 4),
        round(channel_corr_anomaly, 4),
    ]
    return {
        "features": {
            "ela_mean": round(ela_mean, 3),
            "ela_hotspot_ratio": round(ela_hotspot_ratio, 4),
            "sharpness_cv": round(sharpness_cv, 3),
            "fft_high_freq_ratio": round(fft_high_freq_ratio, 4),
            "noise_residual_std": round(noise_residual_std, 3),
            "channel_corr_anomaly": round(channel_corr_anomaly, 4),
        },
        "feature_vector": vector,
        "suspicious_regions": suspicious_regions,
    }


def analyze_deepfake_image(image_bytes: bytes, filename: str = "image.png") -> Dict[str, Any]:
    arr = np.frombuffer(image_bytes, dtype=np.uint8)
    img_bgr = cv2.imdecode(arr, cv2.IMREAD_COLOR)
    if img_bgr is None:
        return {"success": False, "error": "Unable to decode uploaded image. Use a valid PNG, JPG, or WEBP file."}

    h, w = img_bgr.shape[:2]
    meta = _inspect_image_metadata(image_bytes)
    faces = detect_faces_bgr(img_bgr)
    forensics = extract_image_forensic_features(img_bgr)
    feat = forensics["features"]
    suspicious_regions = list(forensics["suspicious_regions"])

    # Face boundary vs background sharpness/noise check when faces detected
    face_anomalies: List[str] = []
    if faces["faces_detected"] > 0:
        gray = cv2.cvtColor(img_bgr, cv2.COLOR_BGR2GRAY)
        bg_lap = float(cv2.Laplacian(gray, cv2.CV_64F).var()) + 1e-6
        for idx, fb in enumerate(faces["boxes"]):
            fx, fy, fw, fh = fb["box_px"]
            fx2, fy2 = min(w, fx + fw), min(h, fy + fh)
            if fw > 16 and fh > 16:
                crop = gray[fy:fy2, fx:fx2]
                face_lap = float(cv2.Laplacian(crop, cv2.CV_64F).var())
                ratio = face_lap / bg_lap
                fb["sharpness_ratio_vs_frame"] = round(ratio, 2)
                if ratio < 0.35:
                    msg = f"Face #{idx+1} exhibits over-smoothed skin texture ({ratio:.2f}x frame sharpness)."
                    face_anomalies.append(msg)
                    suspicious_regions.append({
                        "x_pct": fb["x_pct"],
                        "y_pct": fb["y_pct"],
                        "w_pct": fb["w_pct"],
                        "h_pct": fb["h_pct"],
                        "ela_delta": round(ratio, 2),
                        "reason": msg,
                    })

    # Calibrated ML classifier + SHAP
    model_registry.ensure_models_loaded()
    ml_prob = float(model_registry.image_forensic_pipeline.predict_proba([forensics["feature_vector"]])[0][1])
    shap_info = explain_tabular_model_shap(model_key="image", feature_vector=forensics["feature_vector"])

    # Multi-signal corroboration scoring (never declares fake from metadata or 1 cue alone)
    indicators: List[Dict[str, Any]] = []
    signal_score = 0.0
    has_ai_meta = len(meta["ai_tags"]) > 0
    has_edit_meta = len(meta["editing_tags"]) > 0
    has_ela_hotspot = feat["ela_hotspot_ratio"] >= 0.025 or len(forensics["suspicious_regions"]) >= 2
    has_fft_smooth = feat["fft_high_freq_ratio"] < 0.14
    has_noise_flat = feat["noise_residual_std"] < 1.9

    if has_ai_meta:
        signal_score += 28.0
        indicators.append({
            "indicator": "AI generation software tag in metadata",
            "detail": f"Detected metadata/header markers matching: {', '.join(meta['ai_tags'])}.",
            "severity": "HIGH",
        })
    if has_edit_meta:
        signal_score += 18.0
        indicators.append({
            "indicator": "Graphics editor signature in EXIF/PNG",
            "detail": f"Editing software trace found: {', '.join(meta['editing_tags'])}. (Editing alone is not proof of deepfake.)",
            "severity": "MEDIUM",
        })
    if has_ela_hotspot:
        signal_score += 24.0
        indicators.append({
            "indicator": "Error Level Analysis (ELA) spatial hotspots",
            "detail": f"{len(forensics['suspicious_regions'])} spatial block(s) show elevated compression residual ({feat['ela_hotspot_ratio']*100:.2f}% hotspot pixels).",
            "severity": "HIGH" if len(forensics["suspicious_regions"]) >= 2 else "MEDIUM",
        })
    if feat["sharpness_cv"] >= 0.72:
        signal_score += 16.0
        indicators.append({
            "indicator": "Inconsistent block sharpness variance",
            "detail": f"Laplacian sharpness coefficient of variation is {feat['sharpness_cv']:.2f}, suggesting blended or spliced regions.",
            "severity": "MEDIUM",
        })
    if has_fft_smooth:
        signal_score += 22.0
        indicators.append({
            "indicator": "2D-FFT high-frequency attenuation",
            "detail": f"High-frequency radial energy ratio ({feat['fft_high_freq_ratio']:.3f}) is attenuated, consistent with diffusion/upsampled textures or heavy smoothing.",
            "severity": "MEDIUM",
        })
    if has_noise_flat:
        signal_score += 15.0
        indicators.append({
            "indicator": "Low sensor noise residual variance",
            "detail": f"Noise residual std is {feat['noise_residual_std']:.2f} (natural camera sensors typically retain higher micro-grain unless heavily compressed).",
            "severity": "MEDIUM",
        })
    for fa in face_anomalies:
        signal_score += 18.0
        indicators.append({
            "indicator": "Face-region texture smoothness anomaly",
            "detail": fa,
            "severity": "MEDIUM",
        })

    # Combine ML probability + multi-signal heuristic (capped if only 1 minor cue)
    combined_score = round(min(96.0, 0.45 * (ml_prob * 100.0) + 0.55 * signal_score), 1)
    if len(indicators) <= 1 and combined_score > 48.0:
        combined_score = 46.0  # Safeguard: never rate CRITICAL/HIGH from a single anomaly or metadata alone

    if (w < 120 or h < 120) and combined_score < 55:
        verdict = "Inconclusive"
        risk_level = "MEDIUM"
    elif (has_ai_meta or (has_fft_smooth and has_noise_flat)) and combined_score >= 55:
        verdict = "Potential AI-generated image"
        risk_level = "HIGH" if combined_score < 78 else "CRITICAL"
    elif len(indicators) >= 2 and combined_score >= 45:
        verdict = "Possible manipulated image"
        risk_level = "HIGH" if combined_score >= 52 else "MEDIUM"
    elif len(indicators) == 1 or 26 <= combined_score < 45:
        verdict = "Inconclusive" if has_edit_meta or face_anomalies else "No strong manipulation indicators detected"
        risk_level = "MEDIUM" if combined_score >= 26 else "LOW"
    else:
        verdict = "No strong manipulation indicators detected"
        risk_level = "LOW"

    confidence = round(min(90.0, 52.0 + len(indicators) * 7.5 + (6.0 if w >= 400 and h >= 400 else 0.0)), 1)

    limitations = [
        "Social media recompression (WhatsApp/Instagram/X) strips camera EXIF metadata and alters FFT/ELA frequencies.",
        "This classifier evaluates calibrated statistical spatial/frequency distributions and metadata traces rather than a billion-parameter Vision Transformer.",
        "Always cross-verify controversial visual claims via reverse-image search and trusted primary news sources.",
    ]

    recs = [
        "Perform a reverse-image search before trusting sensational screenshots or viral portraits." if combined_score >= 40 else "Keep source provenance in mind when sharing viral photos online.",
        "Request the original uncompressed camera file if authenticity is critical for financial or legal proof.",
    ]
    if combined_score >= 60:
        recs.append("Avoid transferring money or amplifying content solely on the basis of this image.")

    return {
        "success": True,
        "filename": filename,
        "dimensions": {"width": w, "height": h},
        "verdict": verdict,
        "risk_level": risk_level,
        "risk_score": combined_score,
        "ml_probability_pct": round(ml_prob * 100.0, 1),
        "model_confidence": confidence,
        "faces": faces,
        "metadata": meta,
        "forensic_features": feat,
        "suspicious_regions": suspicious_regions[:6],
        "indicators": indicators,
        "shap_explanation": shap_info,
        "limitations": limitations,
        "explainable_ai": {
            "what_was_detected": f"{verdict} ({len(indicators)} forensic signal(s) triggered)",
            "indicators_count": len(indicators),
            "evidence_items": [
                {"source_modality": "image_forensics", "indicator": ind["indicator"], "detail": ind["detail"], "severity": ind["severity"]}
                for ind in indicators
            ],
            "highlighted_spans": [],
            "could_not_be_verified": [
                "Original camera sensor raw negative / C2PA cryptographic hardware signature could not be independently attested."
            ],
            "model_limitations": limitations,
            "confidence_vs_probability_note": (
                f"Model Confidence ({confidence}%) reflects resolution clarity and signal agreement across ELA, FFT, and YuNet checks. "
                f"Risk Score ({combined_score}/100) represents forensic anomaly strength—not mathematical proof of fabrication."
            ),
            "recommended_actions": recs,
            "shap_explanations": [shap_info] if shap_info.get("shap_supported") else [],
        },
        "recommendations": recs,
    }
