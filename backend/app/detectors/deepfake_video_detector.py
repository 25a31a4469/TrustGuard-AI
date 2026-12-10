"""
Deepfake Video Analyzer for TRUSTGUARD AI.

Supported formats: MP4, MOV, WEBM.

Pipeline:
1. OpenCV VideoCapture metadata extraction (FPS, resolution, duration, frame count).
2. Uniform keyframe extraction (up to 8 frames) + base64 compressed visual timeline thumbnails.
3. Frame-level OpenCV YuNet ONNX face detection + spatial/frequency manipulation forensics.
4. Facial consistency analysis (bounding-box jitter + face sharpness ratio stability across frames).
5. Temporal inconsistency analysis (inter-frame optical/pixel diff coefficient of variation).
6. PyAV audio track extraction + Deepfake Audio & Audio-Visual voice-to-motion envelope check.
7. Calibrated RandomForest video classifier + live SHAP TreeExplainer feature attribution.
"""

from pathlib import Path
from typing import Any, Dict, List
import base64
import io
import os
import tempfile
import av
import cv2
import numpy as np

from app.detectors.audio_service import analyze_audio_forensics
from app.detectors.deepfake_image_detector import detect_faces_bgr, extract_image_forensic_features
from app.services.ml_trainer import model_registry
from app.services.shap_explainer import explain_tabular_model_shap


def _encode_thumb_b64(frame_bgr: np.ndarray, max_w: int = 240) -> str:
    h, w = frame_bgr.shape[:2]
    if w > max_w:
        scale = max_w / float(w)
        frame_bgr = cv2.resize(frame_bgr, (max_w, max(1, int(h * scale))))
    ok, buf = cv2.imencode(".jpg", frame_bgr, [int(cv2.IMWRITE_JPEG_QUALITY), 72])
    if not ok:
        return ""
    return "data:image/jpeg;base64," + base64.b64encode(buf.tobytes()).decode("ascii")


def _extract_audio_and_sync(temp_path: str, face_motion_energies: List[float], duration_sec: float) -> Dict[str, Any]:
    """Decode audio stream via PyAV if present, check synthetic voice & simple RMS/motion sync."""
    sync_info: Dict[str, Any] = {
        "has_audio_track": False,
        "sync_checked": False,
        "av_sync_mismatch_score": 0.15,
        "finding": "No audio track detected or audio-visual alignment could not be measured.",
        "audio_analysis": None,
    }
    try:
        container = av.open(temp_path)
        audio_streams = [s for s in container.streams if s.type == "audio"]
        if not audio_streams:
            container.close()
            return sync_info

        sync_info["has_audio_track"] = True
        resampler = av.audio.resampler.AudioResampler(format="flt", layout="mono", rate=16000)
        chunks = []
        for frame in container.decode(audio=0):
            for out_frame in resampler.resample(frame):
                arr = out_frame.to_ndarray().ravel()
                if arr.size > 0:
                    chunks.append(arr)
            if sum(len(c) for c in chunks) > 16000 * 25:  # cap 25s
                break
        container.close()

        if not chunks:
            return sync_info

        y_audio = np.concatenate(chunks).astype(np.float32)
        if len(y_audio) < 1600:
            return sync_info

        # Encode mono PCM WAV bytes cleanly in memory for audio_service
        import soundfile as sf
        wav_buf = io.BytesIO()
        sf.write(wav_buf, y_audio, 16000, format="WAV")
        audio_res = analyze_audio_forensics(wav_buf.getvalue(), filename="video_audio_track.wav", language="en")
        sync_info["audio_analysis"] = audio_res

        # Compare windowed audio RMS energy with face ROI motion energy if we sampled >= 4 face frames
        if len(face_motion_energies) >= 4:
            bins = len(face_motion_energies)
            seg_len = max(1, len(y_audio) // bins)
            audio_env = [
                float(np.sqrt(np.mean(y_audio[i * seg_len : (i + 1) * seg_len] ** 2)))
                for i in range(bins)
            ]
            a_arr = np.asarray(audio_env, dtype=np.float32)
            m_arr = np.asarray(face_motion_energies, dtype=np.float32)
            if np.std(a_arr) > 1e-5 and np.std(m_arr) > 1e-5:
                corr = float(np.corrcoef(a_arr, m_arr)[0, 1])
                mismatch = round(float(max(0.0, min(1.0, (1.0 - corr) * 0.5))), 3)
                sync_info["sync_checked"] = True
                sync_info["av_sync_correlation"] = round(corr, 3)
                sync_info["av_sync_mismatch_score"] = mismatch
                if mismatch > 0.62:
                    sync_info["finding"] = f"Low audio energy vs facial motion correlation ({corr:.2f}); potential lip-sync or dubbing offset."
                else:
                    sync_info["finding"] = f"Audio energy and facial motion correlation appears consistent ({corr:.2f})."
            else:
                sync_info["finding"] = "Audio track present, but minimal speech/motion variance prevented reliable sync correlation."
        else:
            sync_info["finding"] = "Audio track extracted and inspected; insufficient multi-frame face sightings for lip-sync correlation."
    except Exception as exc:
        sync_info["finding"] = f"Audio stream check skipped: {exc}"
    return sync_info


def analyze_deepfake_video(video_bytes: bytes, filename: str = "sample.mp4") -> Dict[str, Any]:
    ext = Path(filename).suffix.lower() or ".mp4"
    temp_path = None
    try:
        with tempfile.NamedTemporaryFile(suffix=ext, delete=False) as tf:
            tf.write(video_bytes)
            temp_path = tf.name

        cap = cv2.VideoCapture(temp_path)
        if not cap.isOpened():
            return {"success": False, "error": "Unable to open uploaded video file. Verify it is a valid MP4, MOV, or WEBM stream."}

        fps = float(cap.get(cv2.CAP_PROP_FPS) or 25.0)
        if fps <= 0 or fps > 120:
            fps = 25.0
        total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT) or 0)
        width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH) or 0)
        height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT) or 0)

        # Sample up to 8 evenly spaced frames
        sample_limit = 8
        sampled_frames_data: List[Dict[str, Any]] = []
        raw_grays: List[np.ndarray] = []
        face_centers: List[tuple[float, float]] = []
        face_motion_energies: List[float] = []
        prev_face_crop: np.ndarray | None = None

        if total_frames > 0:
            indices = sorted(set(int(x) for x in np.linspace(0, max(0, total_frames - 1), min(sample_limit, total_frames))))
        else:
            indices = list(range(0, 120, 15))

        for fidx in indices:
            cap.set(cv2.CAP_PROP_POS_FRAMES, fidx)
            ok, frame = cap.read()
            if not ok or frame is None:
                continue
            if width == 0 or height == 0:
                height, width = frame.shape[:2]

            ts_sec = round(fidx / fps, 2)
            faces = detect_faces_bgr(frame)
            forensics = extract_image_forensic_features(frame)
            feat = forensics["features"]

            # Frame-level score using image forensic ML pipeline
            model_registry.ensure_models_loaded()
            f_ml_prob = float(model_registry.image_forensic_pipeline.predict_proba([forensics["feature_vector"]])[0][1])
            f_risk = round(min(95.0, f_ml_prob * 70.0 + (22.0 if feat["fft_high_freq_ratio"] < 0.14 else 0.0) + len(forensics["suspicious_regions"]) * 7.0), 1)

            gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
            raw_grays.append(cv2.resize(gray, (160, 90)))

            face_note = "No face detected"
            if faces["faces_detected"] > 0:
                fb = faces["boxes"][0]
                cx = (fb["x_pct"] + fb["w_pct"] * 0.5) / 100.0
                cy = (fb["y_pct"] + fb["h_pct"] * 0.5) / 100.0
                face_centers.append((cx, cy))
                fx, fy, fw, fh = fb["box_px"]
                crop = cv2.resize(gray[max(0, fy) : min(frame.shape[0], fy + fh), max(0, fx) : min(frame.shape[1], fx + fw)], (64, 64))
                if prev_face_crop is not None:
                    face_motion_energies.append(float(np.mean(cv2.absdiff(crop, prev_face_crop))))
                else:
                    face_motion_energies.append(0.0)
                prev_face_crop = crop
                face_note = f"{faces['faces_detected']} face(s) detected (conf {fb['confidence']})"

            suspicious_flag = f_risk >= 48.0
            sampled_frames_data.append({
                "frame_index": int(fidx),
                "timestamp_sec": ts_sec,
                "thumbnail": _encode_thumb_b64(frame),
                "faces_detected": faces["faces_detected"],
                "face_note": face_note,
                "frame_risk_score": f_risk,
                "suspicious": suspicious_flag,
                "fft_high_freq_ratio": feat["fft_high_freq_ratio"],
                "ela_hotspot_ratio": feat["ela_hotspot_ratio"],
            })

        cap.release()

        if not sampled_frames_data:
            return {"success": False, "error": "Could not extract readable video frames from uploaded file."}

        duration_sec = round((total_frames / fps) if total_frames > 0 else sampled_frames_data[-1]["timestamp_sec"], 2)

        # Temporal consistency across sampled frames
        inter_diffs: List[float] = []
        for i in range(1, len(raw_grays)):
            inter_diffs.append(float(np.mean(cv2.absdiff(raw_grays[i], raw_grays[i - 1]))))
        temporal_diff_cv = float(np.std(inter_diffs) / (np.mean(inter_diffs) + 1e-6)) if inter_diffs else 0.2

        # Facial position jitter & boundary noise
        if len(face_centers) >= 2:
            xs = [c[0] for c in face_centers]
            ys = [c[1] for c in face_centers]
            face_jitter_std = float(np.std(np.diff(xs)) + np.std(np.diff(ys))) * 0.5
        else:
            face_jitter_std = 0.015

        frame_risks = [f["frame_risk_score"] for f in sampled_frames_data]
        mean_frame_risk = float(np.mean(frame_risks))
        max_frame_risk = float(np.max(frame_risks))
        suspicious_timestamps = [f["timestamp_sec"] for f in sampled_frames_data if f["suspicious"]]
        boundary_noise_ratio = float(np.mean([f["ela_hotspot_ratio"] * 4.0 for f in sampled_frames_data]))

        # Audio stream & AV sync analysis
        sync_info = _extract_audio_and_sync(temp_path, face_motion_energies, duration_sec)
        av_mismatch = float(sync_info.get("av_sync_mismatch_score", 0.15))

        video_vector = [
            round(mean_frame_risk, 3),
            round(max_frame_risk, 3),
            round(face_jitter_std, 4),
            round(temporal_diff_cv, 4),
            round(boundary_noise_ratio, 4),
            round(av_mismatch, 4),
        ]

        model_registry.ensure_models_loaded()
        ml_prob = float(model_registry.video_forensic_pipeline.predict_proba([video_vector])[0][1])
        shap_info = explain_tabular_model_shap(model_key="video", feature_vector=video_vector)

        indicators: List[Dict[str, Any]] = []
        if len(suspicious_timestamps) >= 2:
            indicators.append({
                "indicator": "Multiple suspicious spatial/frequency keyframes",
                "detail": f"{len(suspicious_timestamps)} sampled frames showed elevated ELA/FFT anomalies at t = {', '.join(f'{t}s' for t in suspicious_timestamps[:5])}.",
                "severity": "HIGH",
            })
        if temporal_diff_cv >= 0.58:
            indicators.append({
                "indicator": "Temporal frame-difference instability",
                "detail": f"Inter-frame transition coefficient of variation is elevated ({temporal_diff_cv:.2f}), which can occur in spliced or frame-interpolated clips.",
                "severity": "MEDIUM",
            })
        if face_jitter_std >= 0.055:
            indicators.append({
                "indicator": "Facial bounding-box jitter across frames",
                "detail": f"Detected face region tracking jitter ({face_jitter_std:.3f}) across sequential frames.",
                "severity": "MEDIUM",
            })
        if sync_info.get("sync_checked") and av_mismatch > 0.62:
            indicators.append({
                "indicator": "Audio-visual energy mismatch",
                "detail": sync_info["finding"],
                "severity": "HIGH",
            })
        audio_res = sync_info.get("audio_analysis")
        audio_risk = float(audio_res.get("combined_risk_score", 0.0)) if (audio_res and audio_res.get("success")) else 0.0
        if audio_risk >= 55:
            indicators.append({
                "indicator": "Synthetic speech indicators in embedded audio track",
                "detail": f"Audio forensic sub-analysis scored {audio_risk:.1f}/100 ({audio_res.get('classification')}).",
                "severity": "HIGH",
            })

        # Honest multi-signal scoring (never declare deepfake from weak/single signals)
        rule_score = len(indicators) * 18.0 + (mean_frame_risk * 0.25) + (audio_risk * 0.25 if audio_risk >= 45 else 0.0)
        combined_score = round(min(96.0, 0.45 * (ml_prob * 100.0) + 0.55 * rule_score), 1)
        if len(indicators) <= 1 and combined_score > 48.0:
            combined_score = 46.0

        if combined_score >= 72 and len(indicators) >= 2:
            verdict = "Potential deepfake or manipulated video"
            risk_level = "CRITICAL" if combined_score >= 80 else "HIGH"
        elif combined_score >= 46 and len(indicators) >= 2:
            verdict = "Possible manipulated or spliced video"
            risk_level = "MEDIUM" if combined_score < 52 else "HIGH"
        elif len(indicators) == 1 or len(sampled_frames_data) < 3:
            verdict = "Inconclusive"
            risk_level = "MEDIUM" if combined_score >= 28 else "LOW"
        else:
            verdict = "No strong video manipulation indicators detected"
            risk_level = "LOW"

        confidence = round(min(89.0, 50.0 + len(sampled_frames_data) * 3.0 + (10.0 if len(face_centers) >= 2 else 0.0) + (6.0 if sync_info["has_audio_track"] else 0.0)), 1)

        limitations = [
            "Frame sampling (up to 8 keyframes) can miss brief single-frame glitches in very long videos.",
            "Heavy platform compression (WhatsApp/YouTube re-encoding) alters spatial FFT and temporal noise metrics.",
            "This module combines OpenCV YuNet face tracking, spatial ELA/FFT, PyAV audio DSP, and calibrated statistical ML — not an end-to-end 3D spatiotemporal transformer.",
        ]
        recs = [
            "Cross-check viral video clips against credible news outlets or official government handles." if combined_score >= 40 else "Keep source provenance in mind for shocking or urgent political/financial clips.",
            "Look for unnatural blinking, jaw-line flickering, or odd audio cadence if impersonation of a known person is suspected.",
        ]

        return {
            "success": True,
            "filename": filename,
            "video_metadata": {
                "resolution": f"{width}x{height}",
                "fps": round(fps, 2),
                "total_frames": total_frames,
                "duration_sec": duration_sec,
                "sampled_frames_count": len(sampled_frames_data),
                "faces_detected_frames": len(face_centers),
            },
            "verdict": verdict,
            "risk_level": risk_level,
            "risk_score": combined_score,
            "ml_probability_pct": round(ml_prob * 100.0, 1),
            "model_confidence": confidence,
            "sampled_frames": sampled_frames_data,
            "suspicious_timestamps_sec": suspicious_timestamps,
            "temporal_metrics": {
                "mean_frame_risk": round(mean_frame_risk, 1),
                "max_frame_risk": round(max_frame_risk, 1),
                "face_jitter_std": round(face_jitter_std, 4),
                "temporal_diff_cv": round(temporal_diff_cv, 3),
                "boundary_noise_ratio": round(boundary_noise_ratio, 4),
            },
            "audio_video_sync": sync_info,
            "indicators": indicators,
            "shap_explanation": shap_info,
            "limitations": limitations,
            "recommendations": recs,
            "explainable_ai": {
                "what_was_detected": f"{verdict} ({len(sampled_frames_data)} frames analyzed)",
                "indicators_count": len(indicators),
                "evidence_items": [
                    {"source_modality": "video_forensics", "indicator": ind["indicator"], "detail": ind["detail"], "severity": ind["severity"]}
                    for ind in indicators
                ],
                "highlighted_spans": [],
                "could_not_be_verified": [
                    "Continuous per-frame 60fps lip phoneme alignment could not be verified without dense neural phoneme-viseme embeddings."
                ],
                "model_limitations": limitations,
                "confidence_vs_probability_note": (
                    f"Model Confidence ({confidence}%) reflects frame/face/audio stream coverage. "
                    f"Risk Score ({combined_score}/100) estimates manipulation likelihood from combined signals."
                ),
                "recommended_actions": recs,
                "shap_explanations": [shap_info] if shap_info.get("shap_supported") else [],
            },
        }
    finally:
        if temp_path and os.path.exists(temp_path):
            try:
                os.unlink(temp_path)
            except Exception:
                pass
