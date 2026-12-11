"""TRUSTGUARD AI Backend Application Package."""

import os
from pathlib import Path
import sys


def _register_windows_runtime_dlls() -> None:
    """Ensure PyPI msvc-runtime DLLs inside the virtualenv are visible to ONNX Runtime."""
    if sys.platform != "win32" or not hasattr(os, "add_dll_directory"):
        return
    candidates = [
        Path(sys.prefix),
        Path(sys.prefix) / "Scripts",
        Path(sys.executable).resolve().parent,
    ]
    for folder in candidates:
        if folder.is_dir():
            try:
                os.add_dll_directory(str(folder))
            except OSError:
                pass
            path_str = str(folder)
            if path_str not in os.environ.get("PATH", ""):
                os.environ["PATH"] = path_str + os.pathsep + os.environ.get("PATH", "")


_register_windows_runtime_dlls()
