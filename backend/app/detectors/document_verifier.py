"""
Fake Screenshot & Document Forensic Verifier.

Inspects payment screenshots, UPI receipts, bank proofs, job offer letters,
government notices, and certificates using:
1. OCR text extraction
2. EXIF / PNG metadata inspection (detecting Photoshop, Canva, GIMP, PicsArt, etc.)
3. Error Level Analysis (ELA) + grid-block sharpness/noise variance anomaly detection
4. Payment & document field consistency checks (UPI IDs, 12-digit UTR/RRN, amounts, dates)

Explicitly never declares a financial payment settled/authentic without bank verification.
"""

from typing import Any, Dict, List
import io
import re
import cv2
import numpy as np
from PIL import Image, ExifTags

from app.detectors.ocr_service import extract_text_from_image_bytes, extract_text_from_pdf_bytes


EDITING_SOFTWARE_SIGNATURES = [
    "photoshop", "adobe", "canva", "gimp", "picsart", "snapseed", "pixellab",
    "corel", "illustrator", "figma", "lightroom", "paint.net", "affinity", "fotor",
]


def _inspect_metadata(image_bytes: bytes) -> Dict[str, Any]:
    meta: Dict[str, Any] = {
        "format": None,
        "mode": None,
        "size": None,
        "software_tags": [],
        "exif_fields_count": 0,
        "raw_highlights": {},
        "editing_tool_detected": False,
    }
    try:
        img = Image.open(io.BytesIO(image_bytes))
        meta["format"] = img.format
        meta["mode"] = img.mode
        meta["size"] = {"width": img.width, "height": img.height}

        # PNG / text chunks
        info_dict = {str(k): str(v) for k, v in (img.info or {}).items() if isinstance(v, (str, int, float))}
        # EXIF tags
        exif = img.getexif()
        exif_map: Dict[str, str] = {}
        if exif:
            for tag_id, val in exif.items():
                tag_name = str(ExifTags.TAGS.get(tag_id, tag_id))
                exif_map[tag_name] = str(val)[:200]

        merged = {**info_dict, **exif_map}
        meta["exif_fields_count"] = len(merged)

        interesting_keys = ["Software", "ProcessingSoftware", "Artist", "DateTime", "DateTimeOriginal", "Make", "Model", "CreatorTool"]
        for k in interesting_keys:
            if k in merged:
                meta["raw_highlights"][k] = merged[k]

        full_meta_str = " ".join(f"{k}:{v}" for k, v in merged.items()).lower()
        found_tools = [tool for tool in EDITING_SOFTWARE_SIGNATURES if tool in full_meta_str]
        meta["software_tags"] = found_tools
        meta["editing_tool_detected"] = len(found_tools) > 0
    except Exception as exc:
        meta["error"] = str(exc)
    return meta


def _compute_ela_and_block_anomalies(image_bytes: bytes) -> Dict[str, Any]:
    """
    Perform Error Level Analysis (JPEG recompression residual) and 4x4 grid Laplacian
    sharpness variance to detect localized text/amount splicing anomalies.
    """
    arr = np.frombuffer(image_bytes, dtype=np.uint8)
    img = cv2.imdecode(arr, cv2.IMREAD_COLOR)
    if img is None:
        return {"ela_mean": 0.0, "ela_max": 0.0, "ela_hotspot_ratio": 0.0, "sharpness_cv": 0.0, "anomalous_regions": []}

    # JPEG recompression at quality 90
    encode_param = [int(cv2.IMWRITE_JPEG_QUALITY), 90]
    ok, enc_buf = cv2.imencode(".jpg", img, encode_param)
    if not ok:
        return {"ela_mean": 0.0, "ela_max": 0.0, "ela_hotspot_ratio": 0.0, "sharpness_cv": 0.0, "anomalous_regions": []}

    recompressed = cv2.imdecode(enc_buf, cv2.IMREAD_COLOR)
    diff = cv2.absdiff(img, recompressed).astype(np.float32)
    diff_gray = np.mean(diff, axis=2)

    ela_mean = float(np.mean(diff_gray))
    ela_std = float(np.std(diff_gray))
    ela_max = float(np.max(diff_gray))
    hotspot_thresh = max(12.0, ela_mean + 3.0 * ela_std)
    hotspot_ratio = float(np.mean(diff_gray > hotspot_thresh))

    # 4x4 spatial grid comparison for localized edit anomalies (e.g., pasted amount digits)
    h, w = diff_gray.shape
    gray_orig = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    block_ela_means: List[float] = []
    block_sharpness: List[float] = []
    anomalous_regions: List[Dict[str, Any]] = []

    rows, cols = 4, 4
    bh, bw = max(1, h // rows), max(1, w // cols)
    for r in range(rows):
        for c in range(cols):
            patch_ela = diff_gray[r * bh : (r + 1) * bh, c * bw : (c + 1) * bw]
            patch_gray = gray_orig[r * bh : (r + 1) * bh, c * bw : (c + 1) * bw]
            b_mean = float(np.mean(patch_ela))
            lap_var = float(cv2.Laplacian(patch_gray, cv2.CV_64F).var())
            block_ela_means.append(b_mean)
            block_sharpness.append(lap_var)

    median_ela = float(np.median(block_ela_means)) if block_ela_means else 0.0
    std_ela_blocks = float(np.std(block_ela_means)) if block_ela_means else 0.0
    for idx, b_mean in enumerate(block_ela_means):
        if b_mean > median_ela + max(3.5, 2.0 * std_ela_blocks):
            r, c = divmod(idx, cols)
            anomalous_regions.append({
                "grid": f"Row {r+1}, Col {c+1}",
                "ela_residual": round(b_mean, 2),
                "note": "Compression residual significantly higher than surrounding regions",
            })

    sharp_mean = float(np.mean(block_sharpness)) if block_sharpness else 1.0
    sharpness_cv = float(np.std(block_sharpness) / (sharp_mean + 1e-5))

    return {
        "ela_mean": round(ela_mean, 2),
        "ela_max": round(ela_max, 2),
        "ela_hotspot_ratio": round(hotspot_ratio * 100, 2),
        "sharpness_cv": round(sharpness_cv, 2),
        "anomalous_regions": anomalous_regions[:6],
    }


def _check_payment_and_doc_consistency(ocr_text: str, doc_type: str) -> Dict[str, Any]:
    lower = (ocr_text or "").lower()
    issues: List[Dict[str, Any]] = []
    extracted_fields: Dict[str, Any] = {}

    # Currency amounts
    amounts = re.findall(r"(?:₹|rs\.?|inr)\s*([0-9,]+(?:\.[0-9]{1,2})?)", ocr_text, flags=re.IGNORECASE)
    extracted_fields["detected_amounts"] = amounts[:8]

    # UPI IDs
    upi_ids = re.findall(r"\b[a-zA-Z0-9._-]{2,}@[a-zA-Z]{2,}\b", ocr_text)
    extracted_fields["upi_ids"] = upi_ids[:6]

    # 12-digit UTR / RRN
    utrs = re.findall(r"\b\d{12}\b", ocr_text)
    extracted_fields["utr_numbers"] = utrs[:5]

    # Timestamps
    times = re.findall(r"\b\d{1,2}:\d{2}\s*(?:am|pm)?\b", ocr_text, flags=re.IGNORECASE)
    extracted_fields["timestamps"] = times[:5]

    is_payment = doc_type in ("payment", "auto") and any(
        k in lower for k in ["upi", "paid", "successful", "transaction", "utr", "google pay", "phonepe", "paytm", "bhim", "bank"]
    )
    is_job_or_govt = any(
        k in lower for k in ["offer letter", "appointment", "government", "ministry", "notice", "certificate", "registration fee", "warrant"]
    )

    if is_payment:
        extracted_fields["detected_category"] = "Payment / UPI Receipt"
        if not utrs and "utr" not in lower and "ref" not in lower:
            issues.append({
                "indicator": "Missing 12-digit UTR / Transaction Reference ID",
                "detail": "Authentic UPI/bank receipts normally display a 12-digit UTR or reference number for reconciliation.",
                "severity": "MEDIUM",
                "weight": 22,
            })
        if len(set(amounts)) > 2:
            issues.append({
                "indicator": "Multiple conflicting currency amounts detected",
                "detail": f"Found differing amounts in receipt text: {', '.join(amounts[:4])}. Verify total vs line items.",
                "severity": "MEDIUM",
                "weight": 18,
            })
        if not times:
            issues.append({
                "indicator": "Missing transaction timestamp",
                "detail": "No clear timestamp detected in payment proof.",
                "severity": "LOW",
                "weight": 10,
            })
        if any(w in lower for w in ["pending", "processing", "scheduled", "collect"]):
            issues.append({
                "indicator": "Payment may NOT be completed ('Pending/Collect/Processing' wording)",
                "detail": "Screenshot contains non-final payment terminology rather than settled confirmation.",
                "severity": "HIGH",
                "weight": 28,
            })

    if is_job_or_govt:
        extracted_fields["detected_category"] = extracted_fields.get("detected_category") or "Official Notice / Offer Document"
        if any(w in lower for w in ["registration fee", "security deposit", "processing fee", "pay to confirm", "paytm", "gpay"]):
            issues.append({
                "indicator": "Fee demand inside job offer or government notice",
                "detail": "Legitimate government notices and reputable employers do not ask candidates to pay fees via UPI/personal accounts.",
                "severity": "CRITICAL",
                "weight": 38,
            })
        if any(w in lower for w in ["digital arrest", "cbi", "ncb", "supreme court", "warrant"]) and ("whatsapp" in lower or "skype" in lower or "transfer" in lower):
            issues.append({
                "indicator": "Fake legal / arrest notice indicator",
                "detail": "Indian courts and police never issue arrest warrants or demand bail transfers over WhatsApp/Skype.",
                "severity": "CRITICAL",
                "weight": 42,
            })

    if not ocr_text.strip():
        issues.append({
            "indicator": "No readable text extracted by OCR",
            "detail": "Image may be blurry, heavily cropped, or non-textual; text consistency could not be verified.",
            "severity": "INFO",
            "weight": 8,
        })

    return {
        "extracted_fields": extracted_fields,
        "consistency_issues": issues,
    }


def _inspect_pdf_metadata(pdf_bytes: bytes) -> Dict[str, Any]:
    meta: Dict[str, Any] = {
        "format": "PDF",
        "mode": "document",
        "size": None,
        "software_tags": [],
        "exif_fields_count": 0,
        "raw_highlights": {},
        "editing_tool_detected": False,
    }
    try:
        from pypdf import PdfReader
        reader = PdfReader(io.BytesIO(pdf_bytes))
        raw_meta = reader.metadata or {}
        highlights = {str(k).lstrip("/"): str(v)[:200] for k, v in raw_meta.items() if v}
        meta["raw_highlights"] = highlights
        meta["exif_fields_count"] = len(highlights)
        meta["pages"] = len(reader.pages)
        blob = " ".join(f"{k}:{v}" for k, v in highlights.items()).lower()
        pdf_tools = [*EDITING_SOFTWARE_SIGNATURES, "ilovepdf", "sejda", "smallpdf", "foxit", "pdfescape"]
        found = [t for t in pdf_tools if t in blob]
        meta["software_tags"] = found
        meta["editing_tool_detected"] = len(found) > 0
    except Exception as exc:
        meta["error"] = str(exc)
    return meta


def analyze_document_image(image_bytes: bytes, filename: str = "document.png", doc_type: str = "auto") -> Dict[str, Any]:
    is_pdf = filename.lower().endswith(".pdf") or image_bytes[:5] == b"%PDF-"
    if is_pdf:
        ocr_res = extract_text_from_pdf_bytes(image_bytes, filename=filename)
        if not ocr_res.get("success") and ocr_res.get("error"):
            return {"success": False, "error": ocr_res["error"]}
        metadata = _inspect_pdf_metadata(image_bytes)
        ela = {"ela_mean": 0.0, "ela_max": 0.0, "ela_hotspot_ratio": 0.0, "sharpness_cv": 0.0, "anomalous_regions": []}
    else:
        ocr_res = extract_text_from_image_bytes(image_bytes, filename=filename)
        if not ocr_res.get("success") and ocr_res.get("error"):
            return {"success": False, "error": ocr_res["error"]}
        metadata = _inspect_metadata(image_bytes)
        ela = _compute_ela_and_block_anomalies(image_bytes)

    consistency = _check_payment_and_doc_consistency(ocr_res.get("text", ""), doc_type)

    indicators: List[Dict[str, Any]] = []
    score = 0.0

    if metadata.get("editing_tool_detected"):
        tools = ", ".join(metadata["software_tags"])
        score += 36.0
        indicators.append({
            "indicator": f"Image editing software signature in metadata ({tools})",
            "detail": f"File metadata references image manipulation software ({tools}).",
            "severity": "HIGH",
        })

    if ela.get("anomalous_regions"):
        score += min(28.0, 12.0 + len(ela["anomalous_regions"]) * 5.0)
        indicators.append({
            "indicator": "Localized Error Level Analysis (ELA) compression anomalies",
            "detail": f"Detected {len(ela['anomalous_regions'])} grid zone(s) with irregular recompression residuals (possible pasted text/digits).",
            "severity": "MEDIUM",
        })

    if ela.get("ela_hotspot_ratio", 0) > 2.5:
        score += 14.0
        indicators.append({
            "indicator": "Elevated localized pixel tampering hotspot density",
            "detail": f"{ela['ela_hotspot_ratio']}% of pixels exceed 3-sigma ELA residual threshold.",
            "severity": "MEDIUM",
        })

    for issue in consistency["consistency_issues"]:
        score += issue.get("weight", 10)
        indicators.append({
            "indicator": issue["indicator"],
            "detail": issue["detail"],
            "severity": issue["severity"],
        })

    score = min(97.0, score)
    if score >= 70:
        risk_level = "CRITICAL"
        verdict = "High Tampering / Fraud Risk Detected"
    elif score >= 45:
        risk_level = "HIGH"
        verdict = "Suspicious Anomalies Detected — Manual Verification Required"
    elif score >= 22:
        risk_level = "MEDIUM"
        verdict = "Minor Inconsistencies / Unverified Fields"
    else:
        risk_level = "LOW"
        verdict = "No Obvious Editing Artifacts Detected (Still Unverified by Bank)"

    confidence = min(88.0, 46.0 + (16.0 if ocr_res.get("text") else 0.0) + (12.0 if metadata.get("exif_fields_count", 0) > 0 else 4.0) + (10.0 if indicators else 4.0))

    forensic_detail = "PDF structure, " if is_pdf else f"JPEG ELA (mean residual {ela.get('ela_mean', 0)}), "
    return {
        "success": True,
        "filename": filename,
        "verdict": verdict,
        "risk_score": round(score, 1),
        "risk_level": risk_level,
        "detection_confidence": round(confidence, 1),
        "ocr": {
            "text": ocr_res.get("text", ""),
            "line_count": ocr_res.get("line_count", 0),
            "avg_confidence": ocr_res.get("avg_confidence", 0.0),
            "engine": ocr_res.get("engine", "OCR"),
        },
        "metadata": metadata,
        "forensics_ela": ela,
        "extracted_fields": consistency["extracted_fields"],
        "indicators": indicators,
        "explanation": (
            f"Inspected '{filename}' via {ocr_res.get('engine', 'OCR')} ({ocr_res.get('line_count', 0)} lines), metadata, "
            f"{forensic_detail}and receipt/document field rules. "
            f"Found {len(indicators)} forensic/consistency signal(s)."
        ),
        "recommendations": [
            "NEVER hand over goods or mark an invoice paid based solely on a WhatsApp payment screenshot.",
            "Verify credited funds directly inside your official banking app or UPI transaction history using the 12-digit UTR.",
            "For job offers or government notices, verify independently on the organization's official .gov.in or corporate careers portal.",
        ],
        "limitations": [
            "Messaging apps (WhatsApp/Telegram) compress images and strip original EXIF metadata, which reduces forensic metadata visibility.",
            "ELA highlights recompression differences, not cryptographic bank truth; TrustGuard AI cannot confirm whether bank funds actually settled.",
        ],
    }
