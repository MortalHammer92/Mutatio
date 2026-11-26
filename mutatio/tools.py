"""Find the external engines (FFmpeg, FFprobe, Pandoc, Typst) and run them without a console window."""

from __future__ import annotations

import shutil
import subprocess
import sys
from pathlib import Path


def _candidate_folders() -> list[Path]:
    folders = []
    if getattr(sys, "frozen", False):
        # Installed version: the engines ship in the app's "tools" folder
        base = Path(getattr(sys, "_MEIPASS", Path(sys.executable).parent))
        exe = Path(sys.executable).parent
        folders += [base / "tools", exe / "tools",
                     exe.parent / "Resources" / "tools"]  # macOS: Mutatio.app/Contents/Resources
    folders.append(Path(__file__).resolve().parent.parent / "tools")  # developer version
    return folders


def find(name: str) -> str | None:
    exe = name + (".exe" if sys.platform == "win32" else "")
    for folder in _candidate_folders():
        if (folder / exe).is_file():
            return str(folder / exe)
    return shutil.which(name)


def run(command: list[str], **kwargs) -> subprocess.CompletedProcess:
    """subprocess.run without a flashing console on Windows."""
    if sys.platform == "win32":
        kwargs.setdefault("creationflags", 0x08000000)  # CREATE_NO_WINDOW
    return subprocess.run(command, capture_output=True, text=True, encoding="utf-8",
                          errors="replace", **kwargs)


def popen(command: list[str], **kwargs) -> subprocess.Popen:
    """Start a program and merge its two outputs into one.

    Important on Windows: if stdout is read while stderr fills up in another pipe
    (only 4 KB), the program freezes until it is emptied. A single output = no freeze.
    """
    if sys.platform == "win32":
        kwargs.setdefault("creationflags", 0x08000000)
    return subprocess.Popen(command, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                            stderr=subprocess.STDOUT, text=True, encoding="utf-8", errors="replace", **kwargs)


def available_engines() -> dict[str, bool]:
    return {name: find(name) is not None for name in ("ffmpeg", "ffprobe", "pandoc", "typst")}


def find_libreoffice() -> str | None:
    """LibreOffice, if the user has it: it prints Word/ODT/RTF documents exactly as they look."""
    candidates = [shutil.which("soffice"), shutil.which("libreoffice")]
    if sys.platform == "win32":
        import os
        for base in (os.environ.get("ProgramFiles"), os.environ.get("ProgramFiles(x86)")):
            if base:
                candidates.append(str(Path(base) / "LibreOffice" / "program" / "soffice.exe"))
    elif sys.platform == "darwin":
        candidates.append("/Applications/LibreOffice.app/Contents/MacOS/soffice")
    return next((c for c in candidates if c and Path(c).is_file()), None)


def has_microsoft_word() -> bool:
    """Microsoft Word installed on Windows (it can be driven to export a PDF)."""
    if sys.platform != "win32":
        return False
    try:
        import winreg
        winreg.CloseKey(winreg.OpenKey(winreg.HKEY_CLASSES_ROOT, r"Word.Application\CurVer"))
        return True
    except OSError:
        return False
