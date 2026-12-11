
"""
OCR Service for TRUSTGUARD AI (Images + Scanned & Digital PDFs).

Architecture:
1. Windows DLL Safety: Ensures msvc-runtime DLLs (`msvcp140.dll`, `vcruntime140_1.dll`) inside
   the Python virtualenv are registered before importing ONNX Runtime / RapidOCR.
2. Primary Engine: RapidOCR (`onnxruntime`).
   - On Linux/Render (512MB tier): Runs inside a bounded subprocess with <=1280px downscaling
     so ONNX heap is immediately freed back to the OS.
   - On Windows: Runs RapidOCR cleanly in-process once DLLs are registered.
3. Reliable Windows Fallback (`Windows.Media.Ocr`):
   - Emits Base64-encoded UTF-8 JSON from PowerShell so console line wrapping and raw control
     characters never corrupt JSON parsing ("Invalid control character at line 1...").
   - Includes a defensive JSON sanitizer fallback if malformed text output is encountered.
4. PDF Extraction (`pypdf` + `pypdfium2`):
   - Extracts selectable text from digital PDFs via `pypdf` and renders scanned PDF pages cleanly
     via `pypdfium2` to pass through RapidOCR / WinOCR.
"""

from typing import Any, Dict, List
import base64
import io
import json
import logging
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import unicodedata
import cv2
import numpy as np

from app import _register_windows_runtime_dlls


logger = logging.getLogger("trustguard.ocr")


_WIN_OCR_SCRIPT = r"""
param([string]$ImagePath)
$ErrorActionPreference = 'Stop'
[Console]::OutputEncoding = [System.Text.Encoding]::UTF8
Add-Type -AssemblyName System.Runtime.WindowsRuntime
$null = [Windows.Storage.StorageFile, Windows.Storage, ContentType=WindowsRuntime]
$null = [Windows.Graphics.Imaging.BitmapDecoder, Windows.Graphics, ContentType=WindowsRuntime]
$null = [Windows.Media.Ocr.OcrEngine, Windows.Foundation, ContentType=WindowsRuntime]
$asTaskGeneric = ([System.WindowsRuntimeSystemExtensions].GetMethods() | Where-Object {
    $_.Name -eq 'AsTask' -and $_.GetParameters().Count -eq 1 -and $_.GetParameters()[0].ParameterType.Name -eq 'IAsyncOperation`1'
})[0]
function Await($WinRtTask, $ResultType) {
    $asTask = $asTaskGeneric.MakeGenericMethod($ResultType)
    $netTask = $asTask.Invoke($null, @($WinRtTask))
    $netTask.Wait(-1) | Out-Null
    $netTask.Result
}
$file = Await ([Windows.Storage.StorageFile]::GetFileFromPathAsync($ImagePath)) ([Windows.Storage.StorageFile])
$stream = Await ($file.OpenAsync([Windows.Storage.FileAccessMode]::Read)) ([Windows.Storage.Streams.IRandomAccessStream])
$decoder = Await ([Windows.Graphics.Imaging.BitmapDecoder]::CreateAsync($stream)) ([Windows.Graphics.Imaging.BitmapDecoder])
$bitmap = Await ($decoder.GetSoftwareBitmapAsync()) ([Windows.Graphics.Imaging.SoftwareBitmap])
$engine = [Windows.Media.Ocr.OcrEngine]::TryCreateFromUserProfileLanguages()
if ($null -eq $engine) {
    $lang = New-Object Windows.Globalization.Language("en-US")
    $engine = [Windows.Media.Ocr.OcrEngine]::TryCreateFromLanguage($lang)
}
$res = Await ($engine.RecognizeAsync($bitmap)) ([Windows.Media.Ocr.OcrResult])
$lines = @($res.Lines | ForEach-Object { [string]$_.Text })
$stream.Dispose()
$payload = @{ text = [string]$res.Text; lines = $lines } | ConvertTo-Json -Depth 4 -Compress
$bytes = [System.Text.Encoding]::UTF8.GetBytes($payload)
Write-Output ("TG_B64:" + [Convert]::ToBase64String($bytes))
"""

_RAPID_SUBPROCESS_SCRIPT = r"""
import json, os, sys
os.environ.setdefault("OMP_NUM_THREADS", "1")
os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")
os.environ.setdefault("MKL_NUM_THREADS", "1")
os.environ.setdefault("MALLOC_ARENA_MAX", "2")
if sys.platform == "win32":
    try:
        from app import _register_windows_runtime_dlls
        _register_windows_runtime_dlls()
    except Exception:
        pass
from rapidocr_onnxruntime import RapidOCR

img_path = sys.argv[1]
try:
    engine = RapidOCR(
        use_cls=False,
        max_side_len=736,
        det_limit_side_len=736,
        det_limit_type="max",
        rec_batch_num=1,
        intra_op_num_threads=1,
        inter_op_num_threads=1,
    )
except TypeError:
    engine = RapidOCR()

try:
    result, _ = engine(img_path, use_cls=False)
except TypeError:
    result, _ = engine(img_path)
lines = []
texts = []
confs = []
if result:
    for item in result:
        if len(item) >= 3:
            box, txt, conf = item[0], str(item[1]).strip(), float(item[2])
            if txt:
                texts.append(txt)
                confs.append(conf)
                lines.append({
                    "text": txt,
                    "confidence": round(conf * 100, 1),
                    "box": [[int(pt[0]), int(pt[1])] for pt in box] if box else [],
                })
avg_conf = round((sum(confs) / len(confs) * 100), 1) if confs else 0.0
print(json.dumps({
    "success": True,
    "text": "\n".join(texts),
    "lines": lines,
    "avg_confidence": avg_conf,
    "engine": "RapidOCR (isolated)",
}))
"""

_WIN_OCR_SCRIPT_PATH = os.path.join(tempfile.gettempdir(), "trustguard_win_ocr_v2.ps1")
_rapid_engine = None


def _ensure_ps_script() -> str:
    with open(_WIN_OCR_SCRIPT_PATH, "w", encoding="utf-8") as f:
        f.write(_WIN_OCR_SCRIPT)
    return _WIN_OCR_SCRIPT_PATH


def parse_win_ocr_response(raw_out: str) -> Dict[str, Any]:
    """
    Safely parse WinOCR PowerShell output:
    1. Handles Base64-encoded UTF-8 JSON (`TG_B64:...`).
    2. Safely sanitizes raw control characters (`\\x00-\\x1f`) and malformed JSON quotes/newlines.
    """
    raw = (raw_out or "").strip()
    if not raw:
        return {"text": "", "lines": []}

    json_str = raw
    if "TG_B64:" in raw:
        b64_part = raw.split("TG_B64:", 1)[1].strip()
        # Strip any PowerShell line-wrapping whitespace inside Base64 stream
        b64_clean = re.sub(r"\s+", "", b64_part)
        json_str = base64.b64decode(b64_clean).decode("utf-8", errors="replace")

    try:
        parsed = json.loads(json_str, strict=False)
    except json.JSONDecodeError:
        # Sanitize unescaped ASCII control characters (0x00..0x1F) inside malformed JSON strings
        cleaned = re.sub(r"[\x00-\x08\x0b\x0c\x0e-\x1f]", " ", json_str)
        cleaned = cleaned.replace("\r\n", "\\n").replace("\r", "\\n").replace("\n", "\\n")
        parsed = json.loads(cleaned, strict=False)

    if not isinstance(parsed, dict):
        raise ValueError("WinOCR response is not a JSON object.")
    return parsed


def _try_windows_ocr(proc_img: np.ndarray) -> Dict[str, Any]:
    tmp_file = tempfile.NamedTemporaryFile(suffix=".png", delete=False)
    tmp_path = tmp_file.name
    tmp_file.close()
    try:
        cv2.imwrite(tmp_path, proc_img)
        ps_path = _ensure_ps_script()
        raw_bytes = subprocess.check_output(
            ["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", ps_path, "-ImagePath", tmp_path],
            timeout=15,
            stderr=subprocess.STDOUT,
        )
        out = raw_bytes.decode("utf-8", errors="replace").strip()
        parsed = parse_win_ocr_response(out)
        raw_lines = parsed.get("lines") or []
        if isinstance(raw_lines, str):
            raw_lines = [raw_lines]
        lines = [{"text": str(ln).strip(), "confidence": 88.0, "box": []} for ln in raw_lines if str(ln).strip()]
        text = "\n".join(l["text"] for l in lines) if lines else str(parsed.get("text") or "").strip()
        return {
            "success": True,
            "text": text,
            "lines": lines,
            "avg_confidence": 88.0 if lines else 0.0,
            "engine": "Windows.Media.Ocr",
        }
    finally:
        if os.path.exists(tmp_path):
            try:
                os.unlink(tmp_path)
            except OSError:
                pass


def _try_rapid_ocr_inprocess(proc_img: np.ndarray) -> Dict[str, Any]:
    global _rapid_engine
    _register_windows_runtime_dlls()
    if _rapid_engine is None:
        from rapidocr_onnxruntime import RapidOCR
        try:
            _rapid_engine = RapidOCR(use_cls=False, max_side_len=1280)
        except TypeError:
            _rapid_engine = RapidOCR()
    result, _ = _rapid_engine(proc_img)
    lines: List[Dict[str, Any]] = []
    texts: List[str] = []
    confs: List[float] = []
    if result:
        for item in result:
            if len(item) >= 3:
                box, txt, conf = item[0], str(item[1]).strip(), float(item[2])
                if txt:
                    texts.append(txt)
                    confs.append(conf)
                    lines.append({
                        "text": txt,
                        "confidence": round(conf * 100, 1),
                        "box": [[int(pt[0]), int(pt[1])] for pt in box] if box else [],
                    })
    avg_conf = (sum(confs) / len(confs) * 100) if confs else 0.0
    return {
        "success": True,
        "text": "\n".join(texts),
        "lines": lines,
        "avg_confidence": round(avg_conf, 1),
        "engine": "RapidOCR (ONNX Runtime)",
    }


def _try_rapid_ocr_subprocess(proc_img: np.ndarray) -> Dict[str, Any]:
    """Run RapidOCR in a short-lived memory-bounded subprocess so OS reclaims ONNX RAM immediately."""
    tmp_file = tempfile.NamedTemporaryFile(suffix=".png", delete=False)
    tmp_path = tmp_file.name
    tmp_file.close()
    try:
        cv2.imwrite(tmp_path, proc_img)
        env = os.environ.copy()
        env.update({
            "OMP_NUM_THREADS": "1",
            "OPENBLAS_NUM_THREADS": "1",
            "MKL_NUM_THREADS": "1",
            "MALLOC_ARENA_MAX": "2",
        })
        completed = subprocess.run(
            [sys.executable, "-c", _RAPID_SUBPROCESS_SCRIPT, tmp_path],
            capture_output=True,
            text=True,
            timeout=25,
            env=env,
        )
        if completed.returncode != 0:
            err_tail = (completed.stderr or "").strip().splitlines()[-1:]
            raise RuntimeError(f"OCR worker exited ({completed.returncode}) {' '.join(err_tail)}")
        stdout = completed.stdout.strip().splitlines()[-1] if completed.stdout.strip() else "{}"
        return json.loads(stdout)
    finally:
        if os.path.exists(tmp_path):
            try:
                os.unlink(tmp_path)
            except OSError:
                pass


_CLAIM_PROTECTION_WORDS = {
    "said", "says", "announced", "announces", "announce", "banned", "banning", "ban",
    "claim", "claims", "claimed", "confirm", "confirmed", "confirms", "warning", "warn",
    "warns", "alert", "breaking", "news", "urgent", "forward", "forwarded", "share",
    "arrested", "killed", "died", "injured", "scam", "fraud", "fake", "hoax", "rumor",
    "rumour", "official", "government", "govt", "minister", "ministry", "police", "court",
    "supreme", "rbi", "who", "nasa", "pib", "hospital", "patients", "cure", "medicine",
    "vaccine", "virus", "disease", "election", "scheme", "yojana", "rupee", "rupees",
    "inr", "lakh", "crore", "million", "billion", "free", "cashback", "subsidy",
    "account", "bank", "otp", "link", "order", "ordered", "notice", "circular", "today",
    "tonight", "tomorrow", "yesterday", "reportedly", "sources", "leak", "secret",
    "blocked", "suspended", "outage", "breach", "hacked", "leaked",
}

_UI_CHROME_PHRASES = {
    "login", "log in", "sign in", "sign up", "register", "logout", "log out",
    "login vercel", "vercel", "netlify", "render", "backend active", "backend connected",
    "api connected", "api active", "waking backend", "system healthy", "operational",
    "decision support system", "clinical decision support", "clinical decision support system",
    "cdss", "medical dashboard", "patient dashboard", "doctor dashboard", "health dashboard",
    "vitals monitor", "vital signs", "heart rate", "blood pressure", "spo2", "respiratory rate",
    "opd queue", "bed occupancy", "lab reports", "lab results", "patient id", "mrn",
    "icd-10", "icd 10", "triage level", "select patient", "clinical notes", "diagnosis summary",
    "appointment slots", "appointments", "prescriptions", "dashboard", "home", "settings",
    "profile", "menu", "navigation", "search", "notifications", "loading", "submit", "cancel",
    "reload", "refresh", "new tab", "bookmarks", "extensions", "devtools", "inspect",
    "type a message", "send a message", "voice message", "all rights reserved",
    "skip to content", "toggle navigation",
}

_UI_CHROME_TOKENS = {
    "login", "sign", "in", "up", "logout", "register", "vercel", "netlify", "render",
    "localhost", "127.0.0.1", "backend", "frontend", "active", "connected", "api",
    "operational", "decision", "support", "system", "medical", "clinical", "patient",
    "patients", "vitals", "monitor", "bpm", "spo2", "mmhg", "opd", "queue", "triage",
    "dashboard", "home", "settings", "profile", "menu", "navigation", "nav", "tab",
    "bookmarks", "devtools", "inspect", "reload", "refresh", "admin", "panel", "sidebar",
    "lab", "reports", "results", "icd", "10", "mrn", "hr", "bp", "temp", "rr",
}


_UI_CHROME_COMPACT = {re.sub(r"[^a-z0-9]+", "", p) for p in _UI_CHROME_PHRASES}


def _has_unicode_letter_or_digit(text: str) -> bool:
    return any(unicodedata.category(ch)[0] in ("L", "N") for ch in text)


def _has_non_latin_letter(text: str) -> bool:
    return any(ord(ch) > 127 and unicodedata.category(ch).startswith("L") for ch in text)


def _dedupe_consecutive_words(line: str) -> str:
    tokens = line.split()
    if len(tokens) < 2:
        return line
    out: List[str] = []
    prev_norm = ""
    for tok in tokens:
        if re.fullmatch(r"[|\\/=_~^*•·§¶<>\[\]{}]{1,6}", tok):
            continue
        norm = tok.strip(".,!?:;\"'()[]{}").lower()
        has_letter = any(unicodedata.category(ch).startswith("L") for ch in norm)
        if has_letter and len(norm) >= 2 and norm == prev_norm:
            continue
        out.append(tok)
        prev_norm = norm if norm else prev_norm
    return " ".join(out).strip()


def _is_irrelevant_chrome_line(line: str) -> bool:
    s = line.strip()
    if not s or not _has_unicode_letter_or_digit(s):
        return True

    # Always preserve non-Latin / Indian regional script lines containing actual letters
    if _has_non_latin_letter(s):
        return False

    # Split CamelCase merged UI tokens (e.g. LoginVercel -> Login Vercel) for inspection only
    spaced_for_check = re.sub(r"([a-z])([A-Z])", r"\1 \2", s)
    low = re.sub(r"\s+", " ", spaced_for_check.lower()).strip()

    # Pure single isolated non-digit character (OCR border/icon artifact)
    if len(low) == 1 and not low.isdigit():
        return True

    # Local dev / browser URL bar fragments like localhost5173, localhost:5173, 127.0.0.1:8000
    if re.fullmatch(r"(?:https?://)?(?:localhost|127\.0\.0\.1|0\.0\.0\.0)[:/]?\d{2,5}(?:/[\w\-./?=&]*)?", low):
        return True

    # Phone status bar only (clock / signal / battery percentage)
    if re.fullmatch(r"(?:\d{1,2}:\d{2}(?:\s?(?:am|pm))?|4g|5g|lte|volte|wi-?fi|\d{1,3}%|\s)+", low):
        return True

    words = re.findall(r"[a-z0-9]+", low)
    if not words:
        return True

    # Protect genuine sentences or claim-bearing lines (including those mentioning Login/Vercel/Backend/Dashboard)
    if len(words) >= 6:
        return False
    if any(w in _CLAIM_PROTECTION_WORDS for w in words):
        return False
    if re.search(r"[.!?]$", s) and len(words) >= 3:
        return False

    # Short UI/dashboard chrome phrases (spaced or space-collapsed like DECISIONSUPPORTSYSTEM)
    stripped_phrase = re.sub(r"[^a-z0-9.\s-]+", " ", low).strip()
    stripped_phrase = re.sub(r"\s+", " ", stripped_phrase)
    compact_phrase = re.sub(r"[^a-z0-9]+", "", low)
    if stripped_phrase in _UI_CHROME_PHRASES or compact_phrase in _UI_CHROME_COMPACT:
        return True

    # Short line made exclusively of localhost/dev/dashboard UI chrome tokens
    is_dev_or_chrome_token = lambda w: (
        w in _UI_CHROME_TOKENS
        or bool(re.fullmatch(r"localhost\d*", w))
        or bool(re.fullmatch(r"(?:\d{2,5})", w) and "localhost" in stripped_phrase)
    )
    if len(words) <= 5 and all(is_dev_or_chrome_token(w) for w in words):
        return True

    # Unrelated clinical/medical dashboard readout line without sentence context (e.g. "BP 120/80 mmHg", "SpO2 98%")
    if re.fullmatch(r"(?:bp|hr|spo2|temp|rr|bmi|pid|mrn|bed|opd|heart rate|blood pressure)[:\s]*[\d./%-]+\s*(?:mm\s?hg|bpm|%|°?[cf])?", low):
        return True

    return False


def clean_ocr_text(raw_text: str) -> str:
    """
    Lightweight OCR post-processing for display clarity:
    - Removes isolated OCR noise symbols & meaningless characters.
    - Deduplicates consecutive repeated words and duplicate UI labels.
    - Filters obvious non-claim browser/dev/dashboard chrome lines (e.g. localhost5173,
      Login Vercel, Backend Active, DECISION SUPPORT SYSTEM, short medical dashboard readouts)
      while preserving genuine sentences, entities, numbers, multilingual scripts, and claims.
    - Falls back to whitespace-normalized raw_text if nothing remains so evidence is never lost.
    """
    if not raw_text or not raw_text.strip():
        return ""

    normalized = raw_text.replace("\r\n", "\n").replace("\r", "\n")
    normalized = re.sub(r"[\x00-\x08\x0b\x0c\x0e-\x1f]", " ", normalized)

    cleaned_lines: List[str] = []
    prev_line_norm = ""
    seen_short_lines: set[str] = set()

    for raw_line in normalized.split("\n"):
        line = re.sub(r"[ \t]+", " ", raw_line).strip()
        if not line:
            continue
        line = _dedupe_consecutive_words(line)
        if not line:
            continue

        line = re.sub(r"^[|\\/=_~^*•·§¶<>]+\s*", "", line)
        line = re.sub(r"\s*[|\\/=_~^*•·§¶<>]+$", "", line).strip()
        if not line or _is_irrelevant_chrome_line(line):
            continue

        line_norm = re.sub(r"\s+", " ", line.lower()).strip()
        if line_norm == prev_line_norm:
            continue

        word_count = len(line_norm.split())
        if word_count <= 3:
            if line_norm in seen_short_lines:
                continue
            seen_short_lines.add(line_norm)

        cleaned_lines.append(line)
        prev_line_norm = line_norm

    cleaned = "\n".join(cleaned_lines).strip()
    if cleaned:
        return cleaned
    return re.sub(r"[ \t]+", " ", normalized).strip()


def _ocr_bgr_array(img: np.ndarray) -> Dict[str, Any]:
    height, width = img.shape[:2]
    max_dim = max(height, width)
    max_cap = 960.0 if sys.platform != "win32" else 1280.0
    proc = img
    if max_dim > max_cap:
        scale = max_cap / float(max_dim)
        proc = cv2.resize(img, None, fx=scale, fy=scale, interpolation=cv2.INTER_AREA)
    elif max_dim < 480:
        scale = min(1.5, 640.0 / float(max_dim))
        proc = cv2.resize(img, None, fx=scale, fy=scale, interpolation=cv2.INTER_CUBIC)

    ocr_out = None
    errors: List[str] = []

    if sys.platform != "win32":
        try:
            ocr_out = _try_rapid_ocr_subprocess(proc)
        except Exception as exc:
            logger.warning("RapidOCR subprocess failed: %s", exc)
            errors.append(f"RapidOCR: {exc}")
    else:
        try:
            ocr_out = _try_rapid_ocr_inprocess(proc)
        except Exception as exc:
            logger.warning("RapidOCR Windows failed (%s), falling back to Windows.Media.Ocr", exc)
            errors.append(f"RapidOCR: {exc}")

    if ocr_out is None and sys.platform == "win32":
        try:
            ocr_out = _try_windows_ocr(proc)
        except Exception as exc2:
            logger.error("WinOCR fallback failed: %s", exc2)
            errors.append(f"WinOCR: {exc2}")

    if ocr_out is None:
        return {
            "success": False,
            "text": "",
            "raw_text": "",
            "cleaned_text": "",
            "lines": [],
            "line_count": 0,
            "avg_confidence": 0.0,
            "dimensions": {"width": int(width), "height": int(height)},
            "error": f"No OCR engine succeeded ({'; '.join(errors)})",
        }

    raw_text = ocr_out.get("text", "")
    return {
        "success": True,
        "text": raw_text,
        "raw_text": raw_text,
        "cleaned_text": clean_ocr_text(raw_text),
        "lines": ocr_out.get("lines", []),
        "line_count": len(ocr_out.get("lines", [])),
        "avg_confidence": ocr_out.get("avg_confidence", 0.0),
        "engine": ocr_out.get("engine", "OCR"),
        "dimensions": {"width": int(width), "height": int(height)},
        "error": None,
    }


def extract_text_from_image_bytes(image_bytes: bytes, filename: str | None = None) -> Dict[str, Any]:
    """Extract text from image bytes (.png, .jpg, .jpeg, .webp) OR .pdf files."""
    if filename and filename.lower().endswith(".pdf"):
        return extract_text_from_pdf_bytes(image_bytes, filename=filename)
    try:
        arr = np.frombuffer(image_bytes, dtype=np.uint8)
        img = cv2.imdecode(arr, cv2.IMREAD_COLOR)
        if img is None:
            # Check if bytes start with PDF magic header even if filename lacked .pdf suffix
            if image_bytes[:5] == b"%PDF-":
                return extract_text_from_pdf_bytes(image_bytes, filename=filename or "document.pdf")
            return {
                "success": False,
                "text": "",
                "lines": [],
                "line_count": 0,
                "avg_confidence": 0.0,
                "error": "Unable to decode uploaded image file. Ensure it is a valid PNG, JPG, JPEG, or WEBP file.",
                "dimensions": None,
            }
        return _ocr_bgr_array(img)
    except Exception as exc:
        logger.exception("Image OCR failed cleanly")
        return {
            "success": False,
            "text": "",
            "lines": [],
            "line_count": 0,
            "avg_confidence": 0.0,
            "dimensions": None,
            "error": f"OCR processing error: {str(exc)}",
        }


def extract_text_from_pdf_bytes(pdf_bytes: bytes, filename: str = "document.pdf") -> Dict[str, Any]:
    """
    Extract text from digital or scanned PDF documents cleanly:
    1. Try `pypdf` for fast digital text extraction (up to 8 pages).
    2. If scanned/image-only PDF yields sparse text, render up to 4 pages via `pypdfium2`
       and run RapidOCR / WinOCR on rendered pages.
    """
    text_parts: List[str] = []
    page_count = 0
    engine_used = "pypdf"

    try:
        from pypdf import PdfReader
        reader = PdfReader(io.BytesIO(pdf_bytes))
        if reader.is_encrypted:
            return {
                "success": False,
                "text": "",
                "lines": [],
                "line_count": 0,
                "avg_confidence": 0.0,
                "error": "Uploaded PDF is password-encrypted. Provide an unlocked PDF or screenshot.",
                "dimensions": None,
            }
        page_count = len(reader.pages)
        for page in reader.pages[:8]:
            pg_txt = (page.extract_text() or "").strip()
            if pg_txt:
                text_parts.append(pg_txt)
    except Exception as exc:
        logger.warning("pypdf extraction failed for %s: %s", filename, exc)

    digital_text = "\n\n".join(text_parts).strip()
    if len(digital_text) >= 25:
        lines_list = [{"text": ln.strip(), "confidence": 99.0, "box": []} for ln in digital_text.splitlines() if ln.strip()]
        return {
            "success": True,
            "text": digital_text,
            "raw_text": digital_text,
            "cleaned_text": clean_ocr_text(digital_text),
            "lines": lines_list,
            "line_count": len(lines_list),
            "avg_confidence": 99.0,
            "engine": f"pypdf (digital PDF, {page_count} page(s))",
            "page_count": page_count,
            "dimensions": None,
            "error": None,
        }

    # Scanned / image-based PDF fallback via pypdfium2 -> OCR
    ocr_texts: List[str] = []
    ocr_lines: List[Dict[str, Any]] = []
    confs: List[float] = []
    try:
        import pypdfium2 as pdfium
        pdf_doc = pdfium.PdfDocument(pdf_bytes)
        page_count = len(pdf_doc)
        for page_idx in range(min(4, page_count)):
            page = pdf_doc[page_idx]
            bitmap = page.render(scale=1.5)
            pil_img = bitmap.to_pil().convert("RGB")
            bgr_img = cv2.cvtColor(np.array(pil_img), cv2.COLOR_RGB2BGR)
            res = _ocr_bgr_array(bgr_img)
            if res.get("success") and res.get("text"):
                ocr_texts.append(res["text"])
                ocr_lines.extend(res.get("lines", []))
                confs.append(float(res.get("avg_confidence", 0.0)))
                engine_used = f"pypdfium2 + {res.get('engine', 'OCR')}"
        pdf_doc.close()
    except Exception as exc:
        logger.error("Scanned PDF OCR failed for %s: %s", filename, exc)
        if not digital_text:
            return {
                "success": False,
                "text": "",
                "lines": [],
                "line_count": 0,
                "avg_confidence": 0.0,
                "error": f"Unable to read PDF document ({exc}).",
                "dimensions": None,
            }

    combined = "\n\n".join([p for p in [digital_text, *ocr_texts] if p]).strip()
    if not combined:
        return {
            "success": True,
            "text": "",
            "lines": [],
            "line_count": 0,
            "avg_confidence": 0.0,
            "engine": engine_used,
            "page_count": page_count,
            "dimensions": None,
            "error": None,
        }

    avg_c = round(sum(confs) / len(confs), 1) if confs else 90.0
    if not ocr_lines:
        ocr_lines = [{"text": ln.strip(), "confidence": avg_c, "box": []} for ln in combined.splitlines() if ln.strip()]

    return {
        "success": True,
        "text": combined,
        "raw_text": combined,
        "cleaned_text": clean_ocr_text(combined),
        "lines": ocr_lines,
        "line_count": len(ocr_lines),
        "avg_confidence": avg_c,
        "engine": engine_used,
        "page_count": page_count,
        "dimensions": None,
        "error": None,
    }
