"""Point d'entrée : ouvre la fenêtre de l'appli."""

from __future__ import annotations

import json
import sys
from pathlib import Path

import webview

from mutatio import NOM_APPLI
from mutatio.api import Api
from mutatio.dossiers import dossier_appli
from mutatio.installation import desinstaller_si_demande


def dossier_web() -> Path:
    base = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parent))
    return base / "mutatio" / "web"


def brancher_glisser_deposer(fenetre, api: Api) -> None:
    """Récupère les vrais chemins des fichiers déposés (le navigateur seul ne les donne pas)."""
    try:
        from webview.dom import DOMEventHandler
    except ImportError:  # pywebview trop ancien : le bouton « Choisir des fichiers » reste disponible
        return

    def deposes(evenement):
        fichiers = (evenement.get("dataTransfer") or {}).get("files") or []
        chemins = [f.get("pywebviewFullPath") for f in fichiers if f.get("pywebviewFullPath")]
        ajoutes = api.ajouter(chemins)
        fenetre.evaluate_js(f"window.app && window.app.recus({json.dumps(ajoutes)})")

    def rien(_evenement):
        pass

    document = fenetre.dom.document
    document.events.dragenter += DOMEventHandler(rien, True, True)
    document.events.dragover += DOMEventHandler(rien, True, True)
    document.events.drop += DOMEventHandler(deposes, True, True)


def main() -> None:
    api = Api()  # lit les réglages, dont la langue
    if desinstaller_si_demande():  # lancé par Paramètres > Applications > Désinstaller
        return
    dossier_appli()  # crée Téléchargements/<Appli> dès le premier lancement
    fenetre = webview.create_window(
        NOM_APPLI, str(dossier_web() / "index.html"), js_api=api,
        width=1120, height=760, min_size=(920, 640),
        background_color="#111318" if api.lire_reglages().get("theme") != "clair" else "#F4F4F7",
    )
    api._fenetre = fenetre
    fenetre.events.loaded += lambda: brancher_glisser_deposer(fenetre, api)
    # Linux : Qt WebEngine est livré avec l'appli, donc rien à installer à part
    gui = "qt" if sys.platform.startswith("linux") else None
    webview.start(gui=gui, debug="--debug" in sys.argv)


if __name__ == "__main__":
    main()
