"""Installeur Windows de Mutatio (fabriqué en un seul .exe par scripts/construire.py).

Même principe que Pocket Book, sans Inno Setup : une petite fenêtre « Installer »,
puis copie dans %LOCALAPPDATA%\\Programs, raccourcis Bureau + menu Démarrer,
et inscription dans Paramètres > Applications. Aucun droit administrateur.
"""

from __future__ import annotations

import json
import subprocess
import sys
import threading
from pathlib import Path

import webview

from mutatio import NOM_APPLI, VERSION, installation, langues
from mutatio.dossiers import dossier_reglages

RESSOURCES = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parent))


class ApiInstallation:
    def __init__(self):
        self._fenetre = None
        self._etat = {"etape": "accueil", "pct": 0, "erreur": None}
        self._langue = langues.langue_systeme()

    def infos(self) -> dict:
        return {"nom": NOM_APPLI, "version": VERSION, "deja": installation.deja_installe(),
                "langue": self._langue, "langues": langues.LANGUES}

    def choisir_langue(self, code: str) -> str:
        self._langue = code if code in langues.LANGUES else self._langue
        return self._langue

    def installer(self) -> bool:
        if self._etat["etape"] == "en_cours":
            return False
        self._etat = {"etape": "en_cours", "pct": 0, "erreur": None}
        threading.Thread(target=self._installer, daemon=True).start()
        return True

    def _installer(self) -> None:
        def avancer(p: float):
            self._etat["pct"] = round(p * 95)
        try:
            installation.installer(RESSOURCES / "app.zip", avancer)
            self._memoriser_langue()
            self._etat = {"etape": "fini", "pct": 100, "erreur": None}
        except PermissionError:
            self._etat = {"etape": "erreur", "pct": 0, "erreur": "ouvert"}
        except Exception as exc:
            self._etat = {"etape": "erreur", "pct": 0, "erreur": str(exc)}

    def _memoriser_langue(self) -> None:
        """L'appli s'ouvrira dans la langue choisie ici."""
        fichier = dossier_reglages() / "reglages.json"
        try:
            reglages = json.loads(fichier.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            reglages = {}
        reglages["langue"] = self._langue
        fichier.write_text(json.dumps(reglages, ensure_ascii=False, indent=2), encoding="utf-8")

    def etat(self) -> dict:
        return dict(self._etat)

    def ouvrir(self) -> None:
        exe = installation.chemins()["exe"]
        subprocess.Popen([str(exe)], cwd=str(exe.parent))
        self.fermer()

    def fermer(self) -> None:
        if self._fenetre:
            self._fenetre.destroy()


def main() -> None:
    api = ApiInstallation()
    fenetre = webview.create_window(f"{NOM_APPLI} {VERSION}", str(RESSOURCES / "page" / "installation.html"),
                                    js_api=api, width=600, height=470, resizable=False,
                                    background_color="#111318")
    api._fenetre = fenetre
    webview.start()


if __name__ == "__main__":
    main()
