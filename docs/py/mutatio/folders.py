"""Where converted files go: Downloads/<App>/<Images|Documents|...>.

Folders are (re)created right before each conversion: if the user deletes them,
they come back on their own at the next conversion.
"""

from __future__ import annotations

import os
import sys
from pathlib import Path

from . import APP_NAME
from .i18n import folder_name

# Internal keys; the real folder name depends on the language (Videos, Vidéos, Vídeos…)
SUBFOLDERS = ["Images", "Documents", "Videos", "Audio", "Other"]


def downloads_folder() -> Path:
    """The user's real Downloads folder (even if it was moved on Windows)."""
    if sys.platform == "win32":
        try:
            import ctypes
            from ctypes import wintypes

            class GUID(ctypes.Structure):
                _fields_ = [("Data1", wintypes.DWORD), ("Data2", wintypes.WORD),
                            ("Data3", wintypes.WORD), ("Data4", ctypes.c_ubyte * 8)]

            # FOLDERID_Downloads = {374DE290-123F-4565-9164-39C4925E467B}
            guid = GUID(0x374DE290, 0x123F, 0x4565,
                        (ctypes.c_ubyte * 8)(0x91, 0x64, 0x39, 0xC4, 0x92, 0x5E, 0x46, 0x7B))
            path = ctypes.c_wchar_p()
            if ctypes.windll.shell32.SHGetKnownFolderPath(ctypes.byref(guid), 0, None,
                                                         ctypes.byref(path)) == 0:
                result = Path(path.value)
                ctypes.windll.ole32.CoTaskMemFree(path)
                return result
        except Exception:
            pass
    elif sys.platform.startswith("linux"):
        # Linux: the folder set by the user (xdg-user-dir), whatever its language
        try:
            import subprocess
            path = subprocess.run(["xdg-user-dir", "DOWNLOAD"], capture_output=True, text=True,
                                    timeout=3).stdout.strip()
            if path and Path(path) != Path.home() and Path(path).is_dir():
                return Path(path)
        except (OSError, subprocess.SubprocessError):
            pass
    home = Path.home()
    for name in ("Downloads", "Téléchargements", "Descargas", "Download"):
        if (home / name).is_dir():
            return home / name
    return home / "Downloads"


def app_folder(base: Path | None = None) -> Path:
    root = (base or downloads_folder()) / APP_NAME
    root.mkdir(parents=True, exist_ok=True)
    return root


def output_folder(subfolder: str, base: Path | None = None) -> Path:
    """Return the storage folder (named in the chosen language), recreating it if it disappeared."""
    folder = app_folder(base) / folder_name(subfolder)
    folder.mkdir(parents=True, exist_ok=True)
    return folder


def free_path(folder: Path, name: str, ext: str) -> Path:
    """Never overwrite: photo.webp, then photo (2).webp, photo (3).webp..."""
    candidate = folder / f"{name}.{ext}"
    n = 2
    while candidate.exists():
        candidate = folder / f"{name} ({n}).{ext}"
        n += 1
    return candidate


def settings_folder() -> Path:
    if sys.platform == "win32":
        base = Path(os.environ.get("LOCALAPPDATA", Path.home() / "AppData" / "Local"))
    elif sys.platform == "darwin":
        base = Path.home() / "Library" / "Application Support"
    else:
        base = Path(os.environ.get("XDG_CONFIG_HOME", Path.home() / ".config"))
    folder = base / APP_NAME
    folder.mkdir(parents=True, exist_ok=True)
    return folder
