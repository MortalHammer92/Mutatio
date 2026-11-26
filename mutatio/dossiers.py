"""Où ranger les fichiers convertis : Téléchargements/<Appli>/<Images|Documents|...>.

Les dossiers sont (re)créés juste avant chaque conversion : si l'utilisateur les supprime,
ils réapparaissent tout seuls à la conversion suivante.
"""

from __future__ import annotations

import os
import sys
from pathlib import Path

from . import NOM_APPLI
from .langues import nom_dossier

# Clés internes ; le vrai nom du dossier dépend de la langue (Vidéos, Videos, Vídeos…)
SOUS_DOSSIERS = ["Images", "Documents", "Vidéos", "Audio", "Autres"]


def dossier_telechargements() -> Path:
    """Vrai dossier Téléchargements de l'utilisateur (même s'il a été déplacé sous Windows)."""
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
            chemin = ctypes.c_wchar_p()
            if ctypes.windll.shell32.SHGetKnownFolderPath(ctypes.byref(guid), 0, None,
                                                         ctypes.byref(chemin)) == 0:
                resultat = Path(chemin.value)
                ctypes.windll.ole32.CoTaskMemFree(chemin)
                return resultat
        except Exception:
            pass
    elif sys.platform.startswith("linux"):
        # Linux : le dossier défini par l'utilisateur (xdg-user-dir), quelle que soit sa langue
        try:
            import subprocess
            chemin = subprocess.run(["xdg-user-dir", "DOWNLOAD"], capture_output=True, text=True,
                                    timeout=3).stdout.strip()
            if chemin and Path(chemin) != Path.home() and Path(chemin).is_dir():
                return Path(chemin)
        except (OSError, subprocess.SubprocessError):
            pass
    maison = Path.home()
    for nom in ("Downloads", "Téléchargements", "Descargas", "Download"):
        if (maison / nom).is_dir():
            return maison / nom
    return maison / "Downloads"


def dossier_appli(base: Path | None = None) -> Path:
    racine = (base or dossier_telechargements()) / NOM_APPLI
    racine.mkdir(parents=True, exist_ok=True)
    return racine


def dossier_sortie(sous_dossier: str, base: Path | None = None) -> Path:
    """Renvoie le dossier de rangement (nommé dans la langue choisie), en le recréant s'il a disparu."""
    dossier = dossier_appli(base) / nom_dossier(sous_dossier)
    dossier.mkdir(parents=True, exist_ok=True)
    return dossier


def chemin_libre(dossier: Path, nom: str, ext: str) -> Path:
    """Ne jamais écraser : photo.webp, puis photo (2).webp, photo (3).webp..."""
    candidat = dossier / f"{nom}.{ext}"
    n = 2
    while candidat.exists():
        candidat = dossier / f"{nom} ({n}).{ext}"
        n += 1
    return candidat


def dossier_reglages() -> Path:
    if sys.platform == "win32":
        base = Path(os.environ.get("LOCALAPPDATA", Path.home() / "AppData" / "Local"))
    elif sys.platform == "darwin":
        base = Path.home() / "Library" / "Application Support"
    else:
        base = Path(os.environ.get("XDG_CONFIG_HOME", Path.home() / ".config"))
    dossier = base / NOM_APPLI
    dossier.mkdir(parents=True, exist_ok=True)
    return dossier
