"""Trouver les moteurs externes (FFmpeg, FFprobe, Pandoc) et les lancer sans fenêtre noire."""

from __future__ import annotations

import shutil
import subprocess
import sys
from pathlib import Path


def _dossiers_candidats() -> list[Path]:
    dossiers = []
    if getattr(sys, "frozen", False):
        # Version installée : les moteurs sont livrés dans le dossier "outils" de l'appli
        base = Path(getattr(sys, "_MEIPASS", Path(sys.executable).parent))
        exe = Path(sys.executable).parent
        dossiers += [base / "outils", exe / "outils",
                     exe.parent / "Resources" / "outils"]  # macOS : Mutatio.app/Contents/Resources
    dossiers.append(Path(__file__).resolve().parent.parent / "outils")  # version développeur
    return dossiers


def trouver(nom: str) -> str | None:
    exe = nom + (".exe" if sys.platform == "win32" else "")
    for dossier in _dossiers_candidats():
        if (dossier / exe).is_file():
            return str(dossier / exe)
    return shutil.which(nom)


def lancer(commande: list[str], **kwargs) -> subprocess.CompletedProcess:
    """subprocess.run sans console qui clignote sous Windows."""
    if sys.platform == "win32":
        kwargs.setdefault("creationflags", 0x08000000)  # CREATE_NO_WINDOW
    return subprocess.run(commande, capture_output=True, text=True, encoding="utf-8",
                          errors="replace", **kwargs)


def ouvrir(commande: list[str], **kwargs) -> subprocess.Popen:
    """Lance un programme et réunit ses deux sorties en une seule.

    Important sous Windows : si on lit stdout pendant que stderr se remplit dans un autre tuyau
    (4 Ko seulement), le programme se bloque en attendant qu'on le vide. Une seule sortie = pas de blocage.
    """
    if sys.platform == "win32":
        kwargs.setdefault("creationflags", 0x08000000)
    return subprocess.Popen(commande, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                            stderr=subprocess.STDOUT, text=True, encoding="utf-8", errors="replace", **kwargs)


def moteurs_disponibles() -> dict[str, bool]:
    return {nom: trouver(nom) is not None for nom in ("ffmpeg", "ffprobe", "pandoc", "typst")}
