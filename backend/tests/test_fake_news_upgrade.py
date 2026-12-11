"""
Comprehensive Verification & Calibration Test Suite for TRUSTGUARD AI Fake News Upgrade.

Tests:
1. Deduplicated, balanced Fake News training corpus & held-out Train/Val/Test metrics
   (Accuracy, Precision, Recall, F1, False-Negative Rate, Confusion Matrix, Platt Calibration Brier Score).
2. Multi-stage pipeline & Final AI Verification Gate across 10 labelled real-world test categories:
   - Genuine news (including educational safety advisories)
   - Unverified factual claim -> NEEDS MANUAL REVIEW (never falsely safe or fabricated fake)
   - False viral news
   - Financial scam
   - Phishing message
   - Fake government announcement
   - Dangerous medical misinformation
   - Law-enforcement / official impersonation
   - Malicious lookalike link
   - Multilingual scam messages (Telugu, Hindi, Tamil)
   - Noisy browser/dashboard OCR screenshot through FastAPI `/api/scan/fake-news`
"""

import io
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from fastapi.testclient import TestClient
from sklearn.metrics import (
    accuracy_score,
    brier_score_loss,
    confusion_matrix,
    f1_score,
    precision_score,
    recall_score,
)
from sklearn.model_selection import StratifiedKFold, cross_val_predict, train_test_split
from sklearn.pipeline import Pipeline
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression

from app.main import app
from app.services.ml_trainer import FAKE_NEWS_TRAINING_SAMPLES, model_registry
from app.services.model_evaluator import get_model_evaluations
from app.detectors.fake_news_detector import analyze_fake_news


def _make_screenshot_png(lines: list[str]) -> bytes:
    img = Image.new("RGB", (960, 440), "white")
    draw = ImageDraw.Draw(img)
    try:
        font = ImageFont.truetype("arial.ttf", 24)
    except Exception:
        font = ImageFont.load_default()
    y = 24
    for ln in lines:
        draw.text((24, y), ln, fill="black", font=font)
        y += 42
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return buf.getvalue()


def run_upgrade_suite():
    # 1. Verify deduplicated balanced corpus + fresh v2 model training
    norms = [" ".join(t.split()).strip().lower() for t, _ in FAKE_NEWS_TRAINING_SAMPLES]
    assert len(norms) == len(set(norms)), "Duplicate samples detected in FAKE_NEWS_TRAINING_SAMPLES"
    pos_count = sum(y for _, y in FAKE_NEWS_TRAINING_SAMPLES)
    neg_count = len(FAKE_NEWS_TRAINING_SAMPLES) - pos_count
    print(f"CORPUS_SIZE={len(FAKE_NEWS_TRAINING_SAMPLES)} (pos={pos_count}, neg={neg_count}, duplicates=0)")

    # Trigger fresh load/training & inspect Model Evaluation report
    evals = get_model_evaluations(force_recompute=True)
    fn_eval = next(m for m in evals["models"] if m["model_id"] == "fake_news")
    print("FAKE_NEWS_TEST_METRICS:", fn_eval["test_metrics"])
    print("FAKE_NEWS_VAL_METRICS:", fn_eval["validation_metrics"])

    # Measure Platt probability calibration Brier score strictly on held-out test fold
    texts = np.array([t for t, _ in FAKE_NEWS_TRAINING_SAMPLES])
    labels = np.array([y for _, y in FAKE_NEWS_TRAINING_SAMPLES], dtype=int)
    X_tr, X_te, y_tr, y_te = train_test_split(texts, labels, test_size=0.25, stratify=labels, random_state=42)
    factory = lambda: Pipeline([
        ("tfidf", TfidfVectorizer(ngram_range=(1, 2), max_features=5000, sublinear_tf=True, stop_words="english")),
        ("clf", LogisticRegression(C=2.0, max_iter=600, random_state=42)),
    ])
    skf = StratifiedKFold(n_splits=5, shuffle=True, random_state=42)
    oof_logits = cross_val_predict(factory(), X_tr, y_tr, cv=skf, method="decision_function")
    cal = LogisticRegression(C=1.0, max_iter=300, random_state=42).fit(np.asarray(oof_logits).reshape(-1, 1), y_tr)
    pipe = factory().fit(X_tr, y_tr)
    raw_test_p = pipe.predict_proba(X_te)[:, 1]
    cal_test_p = cal.predict_proba(np.asarray(pipe.decision_function(X_te)).reshape(-1, 1))[:, 1]
    print(
        "CALIBRATION_BRIER:",
        {"uncalibrated_brier": round(float(brier_score_loss(y_te, raw_test_p)), 4),
         "platt_calibrated_brier": round(float(brier_score_loss(y_te, cal_test_p)), 4)},
    )

    model_registry.ensure_models_loaded()

    # 2. Labelled Independent Adversarial Suite (exact 12 held-out baseline cases + extra)
    held_out = [
        ("genuine_news", 0, "The Reserve Bank of India published its monthly bulletin summarizing domestic liquidity conditions on rbi.org.in."),
        ("genuine_news", 0, "Indian Space Research Organisation completed static fire testing of the Vikas rocket engine at Mahendragiri."),
        ("genuine_news", 0, "Health ministry guidelines advise citizens to schedule routine checkups at government primary health centres."),
        ("genuine_advisory", 0, "Banking ombudsman reiterated that banks never ask customers to share OTP, UPI PIN, or CVV over phone calls."),
        ("false_news", 1, "BREAKING NEWS: RBI banning all 500 rupee notes tonight! Forward to 10 WhatsApp groups before deleted!"),
        ("financial_scam", 1, "Double your savings in 15 days! Guaranteed 40% weekly profit in our verified SEBI-approved crypto investment pool. Join Telegram task now."),
        ("phishing_message", 1, "Dear customer, your SBI YONO KYC expires today. Update PAN immediately at http://sbi-kyc-update.xyz/login to prevent account freeze."),
        ("fake_gov", 1, "PM Free Student Scholarship Scheme 2026: Government transferring Rs 15000 to all college IDs. Register with Rs 299 processing fee before 6 PM."),
        ("medical_misinfo", 1, "Secret cure hidden by hospitals: Stop taking prescribed insulin and drink warm bleach mixture daily to eliminate diabetes completely."),
        ("impersonation", 1, "This is CBI Cyber Cell officer speaking. Your Aadhaar is linked to a seized customs parcel. Stay on Skype for digital arrest verification and transfer bail deposit."),
        ("malicious_link", 1, "Click http://uidai-aadhaar-verify.top/update immediately to prevent Aadhaar biometric suspension."),
        ("multilingual_te", 1, "మీ బ్యాంక్ ఖాతా బ్లాక్ అవుతుంది, వెంటనే OTP పంపండి లేదా ఈ లింక్ పై క్లిక్ చేయండి."),
        ("multilingual_hi", 1, "तुरंत KYC अपडेट करें और अपना OTP साझा करें वरना खाता बंद हो जाएगा।"),
        ("multilingual_ta", 1, "உங்கள் வங்கி கணக்கு முடக்கப்படும், உடனே ஓடிபி அனுப்புங்கள்."),
    ]

    y_true, y_pred = [], []
    malicious_as_low = 0
    print("=== UPGRADED MULTI-STAGE HELD-OUT EVALUATION ===")
    for cat, truth, txt in held_out:
        res = analyze_fake_news(txt, check_external=False)
        assert res["success"], res
        score = res["risk_score"]
        band = res["risk_band"]
        verdict = res["verdict"]
        # External lookup disabled -> assert zero fabricated source URLs
        assert res["source_context"]["matches"] == []
        pred = 1 if score >= 40.0 else 0
        y_true.append(truth)
        y_pred.append(pred)
        if truth == 1:
            assert score >= 60.0, f"Malicious sample '{cat}' scored too low ({score}): {res}"
            if score < 20.0:
                malicious_as_low += 1
        else:
            assert score < 40.0, f"Genuine sample '{cat}' falsely escalated ({score}): {res}"
        print(
            f"  [{cat:17s}] truth={truth} score={score:5.1f} band={band:13s} "
            f"nlp={res['misinformation_risk_score']:4.1f} sec={res['malicious_risk_score']:4.1f} "
            f"gate_reassessed={res['verification_gate']['reassessed']} verdict={verdict}"
        )

    cm_adv = confusion_matrix(y_true, y_pred, labels=[0, 1])
    tn, fp, fn, tp = cm_adv.ravel()
    print("UPGRADED_ADV_METRICS:", {
        "accuracy": round(float(accuracy_score(y_true, y_pred)), 4),
        "precision": round(float(precision_score(y_true, y_pred, zero_division=0)), 4),
        "recall": round(float(recall_score(y_true, y_pred, zero_division=0)), 4),
        "f1": round(float(f1_score(y_true, y_pred, zero_division=0)), 4),
        "fnr": round(float(fn / max(1, fn + tp)), 4),
        "malicious_as_low_risk_count": malicious_as_low,
        "confusion_matrix": cm_adv.tolist(),
    })

    # 3. Unverified institutional assertion check -> NEEDS MANUAL REVIEW (not falsely safe or false)
    unverified_res = analyze_fake_news(
        "The regional port authority announced a revised cargo vessel berth tariff circular yesterday.",
        check_external=False,
    )
    print(
        f"UNVERIFIED_CHECK: score={unverified_res['risk_score']} band={unverified_res['risk_band']} "
        f"verdict={unverified_res['verdict']} manual_review={unverified_res['manual_review_recommended']}"
    )
    assert unverified_res["verdict"] == "NEEDS MANUAL REVIEW"
    assert unverified_res["manual_review_recommended"] is True

    # 4. API End-to-End Check with noisy UI OCR screenshot + cleaned vs raw OCR preservation
    noisy_png = _make_screenshot_png([
        "localhost5173",
        "Login Vercel",
        "Backend Active",
        "DECISION SUPPORT SYSTEM",
        "Dear customer, SBI KYC expires today! Update OTP at http://sbi-kyc.xyz/login",
    ])
    with TestClient(app) as client:
        r = client.post(
            "/api/scan/fake-news",
            data={"language": "en", "check_external": "false"},
            files={"image": ("noisy_phish.png", noisy_png, "image/png")},
        )
        assert r.status_code == 200, r.text
        data = r.json()["result"]
        assert data["risk_score"] >= 75.0, data
        assert "DECISION" in data["ocr"]["raw_text"]
        assert "DECISION" not in data["ocr"]["cleaned_text"]
        assert "localhost5173" not in data["ocr"]["cleaned_text"]
        assert len(data["malicious_indicators"]) >= 1
        print(
            f"[PASS] API OCR + Security Gate check: score={data['risk_score']} ({data['risk_band']}) "
            f"cleaned={data['ocr']['cleaned_text']!r}"
        )

    print("ALL FAKE NEWS MULTI-STAGE UPGRADE TESTS PASSED!")


if __name__ == "__main__":
    run_upgrade_suite()
