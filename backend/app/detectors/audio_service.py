"""
Deepfake Audio & Voice Impersonation Forensic Analyzer.

Uses PyAV (av) to decode WAV/MP3/M4A/OGG/WEBM without requiring system ffmpeg,
Librosa for acoustic DSP feature extraction (MFCC, spectral contrast, spectral flatness,
pitch/f0 via YIN, zero-crossing rate, RMS voice activity), scikit-learn RandomForest
for baseline acoustic artifact classification, and SpeechRecognition for transcription.
"""

from typing import Any, Dict, List, Optional, Tuple
import io
import re
import wave
import av
import librosa
import numpy as np
import speech_recognition as sr

from app.services.ml_trainer import model_registry


LANGUAGE_STT_CODES = {
    "en": "en-IN",
    "te": "te-IN",
    "hi": "hi-IN",
    "ta": "ta-IN",
    "kn": "kn-IN",
    "ml": "ml-IN",
    "bn": "bn-IN",
}


def decode_audio_bytes(audio_bytes: bytes, target_sr: int = 16000) -> Tuple[np.ndarray, int]:
    """Decode audio bytes (.wav, .mp3, .m4a, .ogg, .webm) to mono float32 numpy array."""
    buf = io.BytesIO(audio_bytes)
    container = av.open(buf)
    audio_streams = [s for s in container.streams if s.type == "audio"]
    if not audio_streams:
        raise ValueError("No audio stream found in uploaded file.")

    resampler = av.AudioResampler(format="flt", layout="mono", rate=target_sr)
    chunks: List[np.ndarray] = []

    for frame in container.decode(audio_streams[0]):
        resampled_frames = resampler.resample(frame)
        if not isinstance(resampled_frames, list):
            resampled_frames = [resampled_frames]
        for rf in resampled_frames:
            arr = rf.to_ndarray()
            if arr.ndim > 1:
                arr = arr.mean(axis=0)
            chunks.append(arr.astype(np.float32))

    # Flush resampler
    flushed = resampler.resample(None)
    if flushed:
        if not isinstance(flushed, list):
            flushed = [flushed]
        for rf in flushed:
            arr = rf.to_ndarray()
            if arr.ndim > 1:
                arr = arr.mean(axis=0)
            chunks.append(arr.astype(np.float32))

    container.close()
    if not chunks:
        raise ValueError("Decoded audio contains zero samples.")
    samples = np.concatenate(chunks)
    # Normalize extreme clipping gently without destroying quiet signal checks
    max_amp = float(np.max(np.abs(samples)))
    if max_amp > 1.0:
        samples = samples / max_amp
    return samples, target_sr


def transcribe_samples(samples: np.ndarray, sr_rate: int = 16000, language: str = "en") -> Dict[str, Any]:
    """Convert float32 samples to 16-bit PCM WAV in memory and run SpeechRecognition."""
    pcm16 = (np.clip(samples, -1.0, 1.0) * 32767.0).astype(np.int16)
    wav_buf = io.BytesIO()
    with wave.open(wav_buf, "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sr_rate)
        wf.writeframes(pcm16.tobytes())
    wav_buf.seek(0)

    recognizer = sr.Recognizer()
    lang_code = LANGUAGE_STT_CODES.get(language, "en-IN")
    try:
        with sr.AudioFile(wav_buf) as source:
            audio_data = recognizer.record(source, duration=45)
        text = recognizer.recognize_google(audio_data, language=lang_code)
        return {
            "transcript": text,
            "stt_status": "transcribed",
            "stt_language": lang_code,
            "stt_note": "Transcribed via speech-to-text.",
        }
    except sr.UnknownValueError:
        return {
            "transcript": "",
            "stt_status": "unintelligible",
            "stt_language": lang_code,
            "stt_note": "Speech was too faint, noisy, or non-verbal to transcribe.",
        }
    except sr.RequestError as exc:
        return {
            "transcript": "",
            "stt_status": "service_unavailable",
            "stt_language": lang_code,
            "stt_note": f"External speech recognition unreachable ({exc}); acoustic forensics still executed.",
        }
    except Exception as exc:
        return {
            "transcript": "",
            "stt_status": "error",
            "stt_language": lang_code,
            "stt_note": f"Speech recognition skipped: {str(exc)}",
        }


def analyze_audio_forensics(
    audio_bytes: bytes,
    filename: str = "audio.wav",
    language: str = "en",
    transcript_override: Optional[str] = None,
) -> Dict[str, Any]:
    """Full acoustic DSP + ML + voice impersonation analysis."""
    samples, sr_rate = decode_audio_bytes(audio_bytes, target_sr=16000)
    duration = float(len(samples) / sr_rate)

    if duration < 0.4:
        return {
            "success": False,
            "error": "Audio clip is shorter than 0.4 seconds; too brief for reliable forensic analysis.",
        }

    # Trim silence edges gently for feature analysis but keep full waveform for UI
    waveform_points = 120
    step = max(1, len(samples) // waveform_points)
    envelope = [
        round(float(np.max(np.abs(samples[i : i + step]))), 4)
        for i in range(0, len(samples), step)
    ][:waveform_points]

    # Voice activity ratio using RMS frame energy
    rms = librosa.feature.rms(y=samples, frame_length=512, hop_length=256)[0]
    rms_thresh = max(0.01, float(np.percentile(rms, 30) * 1.4))
    voiced_ratio = float(np.mean(rms > rms_thresh))
    energy_var = float(np.var(rms))

    # MFCCs
    mfcc = librosa.feature.mfcc(y=samples, sr=sr_rate, n_mfcc=13)
    mfcc_means = [round(float(m), 3) for m in np.mean(mfcc, axis=1)]
    mfcc_vars = [round(float(v), 3) for v in np.var(mfcc, axis=1)]
    mfcc_var_mean = float(np.mean(mfcc_vars[1:])) if len(mfcc_vars) > 1 else float(mfcc_vars[0])

    # Spectral features
    spec_centroid = librosa.feature.spectral_centroid(y=samples, sr=sr_rate)[0]
    spec_flatness = librosa.feature.spectral_flatness(y=samples)[0]
    spec_contrast = librosa.feature.spectral_contrast(y=samples, sr=sr_rate)
    zcr = librosa.feature.zero_crossing_rate(y=samples)[0]

    flatness_mean = float(np.mean(spec_flatness))
    contrast_mean = float(np.mean(spec_contrast))
    centroid_mean = float(np.mean(spec_centroid))
    zcr_mean = float(np.mean(zcr))
    zcr_std = float(np.std(zcr))

    # Fundamental frequency (pitch) via YIN
    f0 = librosa.yin(samples, fmin=65, fmax=420, sr=sr_rate)
    voiced_f0 = f0[(f0 > 70) & (f0 < 410)]
    pitch_mean = float(np.mean(voiced_f0)) if len(voiced_f0) > 5 else 0.0
    pitch_std = float(np.std(voiced_f0)) if len(voiced_f0) > 5 else 0.0

    # ML Acoustic Baseline prediction
    model_registry.ensure_models_loaded()
    feat_vec = np.array([[
        mfcc_var_mean,
        flatness_mean,
        pitch_std,
        zcr_std,
        contrast_mean,
        energy_var,
    ]])
    ml_prob_synthetic = float(model_registry.audio_pipeline.predict_proba(feat_vec)[0][1])

    # Multi-feature forensic rules (never rely on a single feature alone!)
    indicators: List[Dict[str, Any]] = []
    triggered_count = 0

    if pitch_std > 0 and pitch_std < 13.0 and duration >= 1.5:
        triggered_count += 1
        indicators.append({
            "indicator": "Low natural pitch variability",
            "detail": f"Pitch std-dev is {pitch_std:.1f} Hz, indicating unusually steady pitch contour often seen in TTS/vocoders.",
            "severity": "MEDIUM",
        })
    if flatness_mean > 0.045:
        triggered_count += 1
        indicators.append({
            "indicator": "Elevated spectral flatness",
            "detail": f"Mean spectral flatness is {flatness_mean:.4f}, suggesting buzz-like or phase-vocoder harmonic artifacts.",
            "severity": "MEDIUM",
        })
    if mfcc_var_mean < 75.0:
        triggered_count += 1
        indicators.append({
            "indicator": "Over-smoothed MFCC dynamics",
            "detail": f"Mean MFCC variance ({mfcc_var_mean:.1f}) is lower than typical conversational human speech dynamics.",
            "severity": "MEDIUM",
        })
    if energy_var < 0.008 and voiced_ratio > 0.35:
        triggered_count += 1
        indicators.append({
            "indicator": "Compressed syllable energy envelope",
            "detail": f"RMS energy variance ({energy_var:.4f}) shows flat cadence with minimal micro-pauses.",
            "severity": "LOW",
        })
    if voiced_ratio < 0.15:
        indicators.append({
            "indicator": "Low active speech density",
            "detail": f"Only {voiced_ratio*100:.0f}% of frames contain active energy; clip may be mostly silence or noise.",
            "severity": "INFO",
        })

    # Speech-to-text + impersonation context
    if transcript_override and transcript_override.strip():
        stt_res = {
            "transcript": transcript_override.strip(),
            "stt_status": "user_supplied",
            "stt_language": language,
            "stt_note": "Transcript text provided alongside audio.",
        }
    else:
        stt_res = transcribe_samples(samples, sr_rate=sr_rate, language=language)

    transcript_text = stt_res.get("transcript", "")
    impersonation_analysis = analyze_voice_impersonation_context(
        transcript_text,
        acoustic_indicators_count=triggered_count,
        ml_prob_synthetic=ml_prob_synthetic,
    )

    # Combine acoustic ML score + multi-feature rule agreement
    # Enforce rule: NEVER classify as synthetic from a single acoustic feature alone
    acoustic_score = (ml_prob_synthetic * 55.0) + min(45.0, triggered_count * 15.0)
    if triggered_count <= 1 and ml_prob_synthetic < 0.65:
        acoustic_score = min(acoustic_score, 42.0)

    if duration < 1.2 or voiced_ratio < 0.15:
        classification = "Inconclusive"
        acoustic_score = min(acoustic_score, 38.0)
    elif triggered_count >= 2 and acoustic_score >= 55.0:
        classification = "Possible synthetic audio"
    elif triggered_count == 1 and ml_prob_synthetic >= 0.72:
        classification = "Inconclusive"
    else:
        classification = "No strong synthetic indicators detected"

    # Overall audio module score includes voice impersonation urgency if present
    combined_audio_score = max(acoustic_score, impersonation_analysis["impersonation_risk_score"] * 0.85)
    if acoustic_score >= 50 and impersonation_analysis["impersonation_risk_score"] >= 50:
        combined_audio_score = min(98.0, (acoustic_score * 0.5 + impersonation_analysis["impersonation_risk_score"] * 0.6) + 10.0)

    confidence = 48.0
    if duration >= 2.5 and voiced_ratio >= 0.25:
        confidence += 22.0
    if triggered_count >= 2 or triggered_count == 0:
        confidence += 12.0
    if transcript_text:
        confidence += 10.0
    confidence = min(92.0, confidence)
    from app.services.shap_explainer import explain_tabular_model_shap
    shap_info = explain_tabular_model_shap(model_key="audio", feature_vector=feat_vec[0].tolist())

    return {
        "success": True,
        "filename": filename,
        "duration_sec": round(duration, 2),
        "sample_rate": sr_rate,
        "classification": classification,
        "acoustic_risk_score": round(float(acoustic_score), 1),
        "combined_risk_score": round(float(combined_audio_score), 1),
        "model_confidence": round(float(confidence), 1),
        "ml_synthetic_probability": round(ml_prob_synthetic * 100, 1),
        "shap_explanation": shap_info,
        "waveform": envelope,
        "features": {
            "mfcc_means": mfcc_means,
            "mfcc_variance_mean": round(mfcc_var_mean, 2),
            "spectral_centroid_hz": round(centroid_mean, 1),
            "spectral_flatness": round(flatness_mean, 5),
            "spectral_contrast_mean": round(contrast_mean, 2),
            "zero_crossing_rate": round(zcr_mean, 4),
            "zcr_std": round(zcr_std, 4),
            "pitch_mean_hz": round(pitch_mean, 1),
            "pitch_std_hz": round(pitch_std, 1),
            "voiced_activity_pct": round(voiced_ratio * 100, 1),
            "rms_energy_variance": round(energy_var, 5),
        },
        "synthetic_indicators": indicators,
        "transcription": stt_res,
        "voice_impersonation": impersonation_analysis,
        "explanation": (
            f"Acoustic analysis inspected {duration:.1f}s of audio across MFCC dynamics, pitch contour, spectral flatness, "
            f"and energy envelope. Result: '{classification}' ({triggered_count} multi-feature acoustic anomalies flagged; "
            f"baseline acoustic model score {ml_prob_synthetic*100:.0f}%). "
            + (
                "No single audio feature is treated as conclusive proof of voice cloning."
                if classification != "No strong synthetic indicators detected"
                else "Acoustic properties fall within typical conversational bounds, though high-grade voice clones can still evade basic DSP checks."
            )
        ),
        "limitations": [
            "Compressed WhatsApp/call audio codecs (.mp3/.m4a) can mimic smoothing artifacts; do not treat one feature as definitive proof.",
            "Baseline acoustic classifier is trained on statistical DSP feature profiles rather than speaker-specific enrollment.",
            "Acoustic analysis cannot identify the real identity of a speaker from voice traits alone.",
        ],
    }


def analyze_voice_impersonation_context(
    transcript: str,
    acoustic_indicators_count: int = 0,
    ml_prob_synthetic: float = 0.0,
) -> Dict[str, Any]:
    """Detect family/authority impersonation + emergency money request patterns in voice transcript."""
    lower = (transcript or "").lower()
    if not lower.strip():
        return {
            "impersonation_risk_score": 0.0,
            "warning_triggered": False,
            "warning_type": "No transcript available",
            "detected_cues": [],
            "identity_warning": (
                "Speech transcript unavailable. Never rely on voice similarity alone to authorize money transfers."
            ),
            "recommended_action": "If the caller asks for money or OTPs, hang up and call them back on an independently saved number.",
        }

    family_cues = [
        "mom", "dad", "papa", "amma", "nanna", "bro", "brother", "sister", "son", "daughter",
        "uncle", "aunt", "relative", "accident", "hospital", "lost my phone", "new number", "friend's upi",
    ]
    authority_cues = [
        "police", "cbi", "ncb", "customs", "cyber cell", "rbi", "income tax", "trai", "digital arrest",
        "arrest warrant", "bank manager", "kyc", "aadhaar", "court",
    ]
    money_urgency_cues = [
        "send money", "transfer", "upi", "paytm", "gpay", "phonepe", "otp", "pin", "immediately",
        "right now", "urgent", "don't tell anyone", "keep secret", "bail", "fine", "rupees", "rs",
        "dabbulu", "pampandi", "paise", "bhejo",
    ]

    found_family = [c for c in family_cues if re.search(rf"\b{re.escape(c)}\b", lower)]
    found_auth = [c for c in authority_cues if re.search(rf"\b{re.escape(c)}\b", lower)]
    found_money = [c for c in money_urgency_cues if re.search(rf"\b{re.escape(c)}\b", lower)]

    score = 0.0
    if found_family and found_money:
        score += 55.0
    elif found_auth and found_money:
        score += 65.0
    elif found_money:
        score += 28.0

    score += min(25.0, (len(found_family) + len(found_auth) + len(found_money)) * 6.0)
    if acoustic_indicators_count >= 2 or ml_prob_synthetic >= 0.65:
        score += 15.0
    score = min(98.0, score)

    warning_triggered = score >= 45.0
    if found_family and found_money:
        wtype = "Possible Family Member Voice Impersonation & Emergency Money Request"
    elif found_auth and found_money:
        wtype = "Possible Authority / Official Impersonation Scam"
    elif found_money:
        wtype = "Suspicious Financial Request in Voice Message"
    else:
        wtype = "No explicit impersonation money request detected in transcript"

    return {
        "impersonation_risk_score": round(score, 1),
        "warning_triggered": warning_triggered,
        "warning_type": wtype,
        "detected_cues": {
            "family_context": found_family,
            "authority_claims": found_auth,
            "financial_urgency": found_money,
        },
        "identity_warning": (
            "CRITICAL IDENTITY VERIFICATION NOTICE: AI voice cloning can mimic familiar voices, "
            "and TrustGuard AI never claims to identify the real speaker from voice characteristics alone. "
            "Always verify identity by calling the person back on an independently known phone number."
            if warning_triggered
            else "Always verify unexpected financial requests via an independent callback."
        ),
        "recommended_action": (
            "Do NOT transfer money or share OTPs. Hang up and call your family member or official institution on their saved official number."
            if warning_triggered
            else "Remain cautious if the caller later requests urgent payments or secrecy."
        ),
    }
