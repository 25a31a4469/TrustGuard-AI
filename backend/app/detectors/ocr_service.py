"""
OCR Service for TRUSTGUARD AI.

Primary on Windows: Native Windows.Media.Ocr (WinRT) via PowerShell helper (zero external DLL dependencies).
Secondary fallback: RapidOCR (ONNXRuntime) if available in the runtime environment.
"""

from typing import Any, Dict, List
import json
import os
import subprocess
import sys
import tempfile
import cv2
import numpy as np


_WIN_OCR_SCRIPT = r"""
param([string]$ImagePath)
$ErrorActionPreference = 'Stop'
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
$lines = @($res.Lines | ForEach-Object { $_.Text })
$stream.Dispose()
@{ text = $res.Text; lines = $lines } | ConvertTo-Json -Compress
"""

_WIN_OCR_SCRIPT_PATH = os.path.join(tempfile.gettempdir(), "trustguard_win_ocr.ps1")
_rapid_engine = None


def _ensure_ps_script() -> str:
    if not os.path.exists(_WIN_OCR_SCRIPT_PATH):
        with open(_WIN_OCR_SCRIPT_PATH, "w", encoding="utf-8") as f:
            f.write(_WIN_OCR_SCRIPT)
    return _WIN_OCR_SCRIPT_PATH


def _try_windows_ocr(proc_img: np.ndarray) -> Dict[str, Any]:
    tmp_file = tempfile.NamedTemporaryFile(suffix=".png", delete=False)
    tmp_path = tmp_file.name
    tmp_file.close()
    try:
        cv2.imwrite(tmp_path, proc_img)
        ps_path = _ensure_ps_script()
        out = subprocess.check_output(
            ["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", ps_path, "-ImagePath", tmp_path],
            text=True,
            timeout=15,
            stderr=subprocess.STDOUT,
        ).strip()
        if not out:
            return {"success": True, "text": "", "lines": [], "avg_confidence": 0.0}
        parsed = json.loads(out)
        raw_lines = parsed.get("lines") or []
        if isinstance(raw_lines, str):
            raw_lines = [raw_lines]
        lines = [{"text": ln.strip(), "confidence": 88.0, "box": []} for ln in raw_lines if str(ln).strip()]
        text = "\n".join(l["text"] for l in lines) if lines else (parsed.get("text") or "").strip()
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


def _try_rapid_ocr(proc_img: np.ndarray) -> Dict[str, Any]:
    global _rapid_engine
    if _rapid_engine is None:
        from rapidocr_onnxruntime import RapidOCR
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
        "engine": "RapidOCR",
    }


def extract_text_from_image_bytes(image_bytes: bytes, filename: str | None = None) -> Dict[str, Any]:
    """Decode image bytes safely and extract text using available OCR backend."""
    try:
        arr = np.frombuffer(image_bytes, dtype=np.uint8)
        img = cv2.imdecode(arr, cv2.IMREAD_COLOR)
        if img is None:
            return {
                "success": False,
                "text": "",
                "lines": [],
                "line_count": 0,
                "avg_confidence": 0.0,
                "error": "Unable to decode image file.",
                "dimensions": None,
            }

        height, width = img.shape[:2]
        proc = img
        if max(height, width) < 1000:
            scale = 2.0 if max(height, width) < 600 else 1.5
            proc = cv2.resize(img, None, fx=scale, fy=scale, interpolation=cv2.INTER_CUBIC)

        ocr_out = None
        last_err = None
        # Try RapidOCR first if onnxruntime DLL loads, otherwise Windows native OCR
        try:
            ocr_out = _try_rapid_ocr(proc)
        except Exception as exc:
            last_err = str(exc)

        if ocr_out is None and sys.platform == "win32":
            try:
                ocr_out = _try_windows_ocr(proc)
            except Exception as exc2:
                last_err = f"{last_err}; WinOCR: {exc2}"

        if ocr_out is None:
            return {
                "success": False,
                "text": "",
                "lines": [],
                "line_count": 0,
                "avg_confidence": 0.0,
                "dimensions": {"width": int(width), "height": int(height)},
                "error": f"No OCR engine available ({last_err})",
            }

        return {
            "success": True,
            "text": ocr_out["text"],
            "lines": ocr_out["lines"],
            "line_count": len(ocr_out["lines"]),
            "avg_confidence": ocr_out["avg_confidence"],
            "engine": ocr_out.get("engine", "OCR"),
            "dimensions": {"width": int(width), "height": int(height)},
            "error": None,
        }
    except Exception as exc:
        return {
            "success": False,
            "text": "",
            "lines": [],
            "line_count": 0,
            "avg_confidence": 0.0,
            "dimensions": None,
            "error": f"OCR processing error: {str(exc)}",
        }
