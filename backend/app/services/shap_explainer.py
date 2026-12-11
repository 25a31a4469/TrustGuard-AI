"""
SHAP Explainability Service for TRUSTGUARD AI.

Computes genuine Shapley additive feature attributions using the `shap` library:
- `shap.LinearExplainer` for TF-IDF + LogisticRegression text classifiers (Fake News, Scam Text)
  and StandardScaler + LogisticRegression tabular classifiers (Phishing URL).
- `shap.TreeExplainer` for RandomForest classifiers (Deepfake Audio, Deepfake Image, Deepfake Video).

Strictly honest rule:
- Never fabricates SHAP values for heuristic rules or deterministic parsers.
- Returns `shap_supported: False` with an explicit note when a detector does not use a compatible ML model.
"""

from typing import Any, Dict, List, Optional
import importlib.util
import numpy as np

SHAP_AVAILABLE = importlib.util.find_spec("shap") is not None


def _get_shap():
    if not SHAP_AVAILABLE:
        return None
    import shap  # Lazy import saves ~85 MB RSS on server boot until SHAP is invoked
    return shap

from app.services.ml_trainer import (
    AUDIO_FEATURE_NAMES,
    IMAGE_FORENSIC_FEATURE_NAMES,
    PHISHING_FEATURE_NAMES,
    VIDEO_FORENSIC_FEATURE_NAMES,
    _build_image_forensic_dataset,
    _build_phishing_url_dataset,
    _build_synthetic_audio_dataset,
    _build_video_forensic_dataset,
    model_registry,
    FAKE_NEWS_TRAINING_SAMPLES,
)


def _format_shap_payload(
    *,
    model_name: str,
    explainer_type: str,
    feature_names: List[str],
    raw_values: List[Any],
    shap_vals: np.ndarray,
    base_value: float,
    predicted_prob: float,
    top_k: int = 8,
    filter_nonzero: bool = False,
) -> Dict[str, Any]:
    pairs = []
    for idx, fname in enumerate(feature_names):
        sv = float(shap_vals[idx])
        if filter_nonzero and abs(sv) < 1e-6:
            continue
        rv = raw_values[idx]
        pairs.append({
            "feature": str(fname),
            "value": round(float(rv), 4) if isinstance(rv, (int, float, np.floating, np.integer)) else str(rv),
            "shap_value": round(sv, 4),
            "abs_impact": round(abs(sv), 4),
            "direction": "increases_risk" if sv > 0 else "decreases_risk",
        })

    pairs.sort(key=lambda x: x["abs_impact"], reverse=True)
    top_features = pairs[:top_k]
    total_abs = sum(p["abs_impact"] for p in top_features) or 1.0
    for p in top_features:
        p["impact_pct"] = round((p["abs_impact"] / total_abs) * 100.0, 1)

    return {
        "shap_supported": True,
        "model_name": model_name,
        "explainer_type": explainer_type,
        "base_value": round(float(base_value), 4),
        "predicted_risk_probability": round(float(predicted_prob) * 100.0, 1),
        "top_features": top_features,
        "explanation_note": (
            f"Computed live via {explainer_type} on {model_name}. "
            "Positive SHAP values push the model prediction toward elevated risk; negative values push toward benign."
        ),
    }


def explain_fake_news_shap(text: str) -> Dict[str, Any]:
    shap = _get_shap()
    if shap is None:
        return {"shap_supported": False, "model_name": "Fake News Classifier", "note": "SHAP library not installed."}
    try:
        model_registry.ensure_models_loaded()
        pipe = model_registry.fake_news_pipeline
        vec = pipe.named_steps["tfidf"]
        clf = pipe.named_steps["clf"]

        bg_texts = [t for t, _ in FAKE_NEWS_TRAINING_SAMPLES[:24]]
        X_bg = vec.transform(bg_texts)
        X_in = vec.transform([text])

        explainer = shap.LinearExplainer(clf, X_bg)
        sv = explainer.shap_values(X_in)
        if isinstance(sv, list):
            sv_vec = np.asarray(sv[1][0]).ravel()
        elif getattr(sv, "ndim", 1) == 2:
            sv_vec = np.asarray(sv[0]).ravel()
        else:
            sv_vec = np.asarray(sv).ravel()

        feature_names = list(vec.get_feature_names_out())
        row_dense = X_in.toarray()[0]
        # Only present tokens actually occurring in input OR top negative/positive tokens in input
        present_indices = np.where(row_dense > 0)[0]
        if len(present_indices) == 0:
            return {
                "shap_supported": True,
                "model_name": "Fake News TF-IDF Classifier",
                "explainer_type": "shap.LinearExplainer",
                "base_value": round(float(np.atleast_1d(explainer.expected_value)[0]), 4),
                "predicted_risk_probability": round(float(pipe.predict_proba([text])[0][1]) * 100.0, 1),
                "top_features": [],
                "explanation_note": "No vocabulary tokens from the trained TF-IDF vocabulary matched this input.",
            }

        sub_names = [feature_names[i] for i in present_indices]
        sub_vals = [float(row_dense[i]) for i in present_indices]
        sub_shap = sv_vec[present_indices]
        base_val = float(np.atleast_1d(explainer.expected_value)[-1])
        prob = float(pipe.predict_proba([text])[0][1])

        return _format_shap_payload(
            model_name="Fake News TF-IDF Classifier",
            explainer_type="shap.LinearExplainer",
            feature_names=sub_names,
            raw_values=sub_vals,
            shap_vals=sub_shap,
            base_value=base_val,
            predicted_prob=prob,
            top_k=10,
            filter_nonzero=False,
        )
    except Exception as exc:
        return {"shap_supported": False, "model_name": "Fake News Classifier", "note": f"SHAP error: {exc}"}


def explain_tabular_model_shap(
    *,
    model_key: str,
    feature_vector: List[float],
) -> Dict[str, Any]:
    """Compute exact SHAP explanations for tabular Linear (Phishing) or Tree (Audio, Image, Video) pipelines."""
    shap = _get_shap()
    if shap is None:
        return {"shap_supported": False, "model_name": model_key, "note": "SHAP library not installed."}

    model_registry.ensure_models_loaded()
    X_row = np.asarray(feature_vector, dtype=float).reshape(1, -1)

    if model_key == "phishing":
        pipe = model_registry.phishing_pipeline
        X_bg, _ = _build_phishing_url_dataset()
        fnames = PHISHING_FEATURE_NAMES
        label = "Phishing URL Structural Classifier"
        is_tree = False
    elif model_key == "audio":
        pipe = model_registry.audio_pipeline
        X_bg, _ = _build_synthetic_audio_dataset()
        fnames = AUDIO_FEATURE_NAMES
        label = "Deepfake Audio Acoustic RandomForest"
        is_tree = True
    elif model_key == "image":
        pipe = model_registry.image_forensic_pipeline
        X_bg, _ = _build_image_forensic_dataset()
        fnames = IMAGE_FORENSIC_FEATURE_NAMES
        label = "Deepfake Image Forensic RandomForest"
        is_tree = True
    elif model_key == "video":
        pipe = model_registry.video_forensic_pipeline
        X_bg, _ = _build_video_forensic_dataset()
        fnames = VIDEO_FORENSIC_FEATURE_NAMES
        label = "Deepfake Video Temporal RandomForest"
        is_tree = True
    else:
        return {"shap_supported": False, "model_name": model_key, "note": "No SHAP-compatible model registered for this module."}

    try:
        scaler = pipe.named_steps["scaler"]
        clf = pipe.named_steps["clf"]
        X_bg_scaled = scaler.transform(X_bg[:120])
        X_row_scaled = scaler.transform(X_row)

        if is_tree:
            explainer = shap.TreeExplainer(clf)
            sv = explainer.shap_values(X_row_scaled)
            arr = np.asarray(sv)
            if isinstance(sv, list):
                sv_1d = np.asarray(sv[1][0]).ravel()
                base_val = float(np.atleast_1d(explainer.expected_value)[1])
            elif arr.ndim == 3:
                # shap >= 0.45 often returns (n_samples, n_features, n_classes)
                sv_1d = arr[0, :, 1].ravel()
                ev = np.atleast_1d(explainer.expected_value)
                base_val = float(ev[1] if len(ev) > 1 else ev[0])
            else:
                sv_1d = arr[0].ravel()
                base_val = float(np.atleast_1d(explainer.expected_value)[-1])
            explainer_name = "shap.TreeExplainer"
        else:
            explainer = shap.LinearExplainer(clf, X_bg_scaled)
            sv = explainer.shap_values(X_row_scaled)
            sv_1d = np.asarray(sv[1][0] if isinstance(sv, list) else sv[0]).ravel()
            ev = np.atleast_1d(explainer.expected_value)
            base_val = float(ev[-1])
            explainer_name = "shap.LinearExplainer"

        prob = float(pipe.predict_proba(X_row)[0][1])
        return _format_shap_payload(
            model_name=label,
            explainer_type=explainer_name,
            feature_names=fnames,
            raw_values=[float(v) for v in X_row[0]],
            shap_vals=sv_1d,
            base_value=base_val,
            predicted_prob=prob,
            top_k=len(fnames),
            filter_nonzero=False,
        )
    except Exception as exc:
        return {"shap_supported": False, "model_name": label, "note": f"SHAP calculation failed: {exc}"}
