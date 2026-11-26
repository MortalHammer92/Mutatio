"""Le pont entre l'interface (JavaScript) et le moteur (Python).

Chaque méthode publique de `Api` est appelable depuis la page : `await pywebview.api.infos()`.
Elles renvoient toujours des dictionnaires ou des listes simples (sérialisables en JSON).
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
import threading
import uuid
from pathlib import Path

from . import NOM_APPLI, VERSION, formats, outils
from . import langues
from .dossiers import SOUS_DOSSIERS, dossier_appli, dossier_reglages, dossier_sortie
from .langues import _
from .moteur import ErreurConversion, Options, assembler_pdf, convertir

REGLAGES_PAR_DEFAUT = {"theme": "sombre", "langue": None, "qualite": 82, "largeur_max": 0, "retirer_meta": True,
                       "ouvrir_auto": False,
                       "cibles": {}}


def _taille_lisible(octets: int) -> str:
    for unite in ("o", "Ko", "Mo", "Go"):
        if octets < 1024 or unite == "Go":
            return f"{octets:.0f} {unite}" if unite == "o" else f"{octets:.1f} {unite}".replace(".", ",")
        octets /= 1024
    return ""


class Api:
    def __init__(self, base: Path | None = None, dossier_config: Path | None = None):
        self._base = base                    # dossier Téléchargements (remplaçable pour les tests)
        self._config = dossier_config
        self._fichiers: dict[str, dict] = {}
        self._ordre: list[str] = []
        self._verrou = threading.Lock()
        self._travail: threading.Thread | None = None
        self._fenetre = None                 # posé par main.py
        self._derniers: list[Path] = []     # fichiers produits par la dernière conversion
        self._ouvrir = _ouvrir               # remplaçable dans les tests
        self._reglages = self.lire_reglages()
        langues.choisir(self._reglages.get("langue"))

    # ------------------------------------------------------------ informations

    def infos(self) -> dict:
        return {
            "nom": NOM_APPLI,
            "version": VERSION,
            "nb_formats": formats.nombre_de_formats(),
            "familles": [
                {"id": f, "libelle": formats.FAMILLES[f],
                 "sorties": [{"id": s, "libelle": formats.libelle(s)} for s in formats.SORTIES[f]]}
                for f in formats.SORTIES
            ],
            "dossier": str(dossier_appli(self._base)),
            "sous_dossiers": [langues.nom_dossier(d) for d in SOUS_DOSSIERS],
            "langue": langues.courante(),
            "langues": langues.LANGUES,
            "moteurs": outils.moteurs_disponibles(),
            "reglages": self._reglages,
        }

    # ------------------------------------------------------------ réglages

    def _fichier_reglages(self) -> Path:
        return (self._config or dossier_reglages()) / "reglages.json"

    def lire_reglages(self) -> dict:
        reglages = dict(REGLAGES_PAR_DEFAUT)
        try:
            reglages.update(json.loads(self._fichier_reglages().read_text(encoding="utf-8")))
        except (OSError, ValueError):
            pass
        return reglages

    def sauver_reglages(self, nouveaux: dict) -> dict:
        self._reglages.update({k: v for k, v in (nouveaux or {}).items() if k in REGLAGES_PAR_DEFAUT})
        chemin = self._fichier_reglages()
        try:
            chemin.parent.mkdir(parents=True, exist_ok=True)
            temporaire = chemin.with_suffix(".tmp")
            temporaire.write_text(json.dumps(self._reglages, ensure_ascii=False, indent=2), encoding="utf-8")
            os.replace(temporaire, chemin)
        except OSError:
            pass
        return self._reglages

    # ------------------------------------------------------------ file d'attente

    def choisir_langue(self, code: str) -> dict:
        langues.choisir(code)
        self.sauver_reglages({"langue": langues.courante()})
        return self.infos()

    def _public(self, f: dict) -> dict:
        public = {k: f[k] for k in ("id", "nom", "ext", "famille", "taille", "cible", "cibles", "statut",
                                    "pct", "sortie", "erreur")}
        public["dossier"] = langues.nom_dossier(f["dossier"]) if f["dossier"] else None
        return public

    def ajouter(self, chemins: list[str]) -> list[dict]:
        ajoutes = []
        with self._verrou:
            deja = {f["chemin"] for f in self._fichiers.values() if f["statut"] != "termine"}
            for chemin in chemins or []:
                if not chemin:
                    continue
                p = Path(chemin)
                if p.is_dir():
                    for enfant in sorted(p.rglob("*")):
                        if enfant.is_file():
                            ajoutes += self._ajouter_un(enfant, deja)
                elif p.is_file():
                    ajoutes += self._ajouter_un(p, deja)
        return [self._public(f) for f in ajoutes]

    def _ajouter_un(self, p: Path, deja: set) -> list[dict]:
        if str(p) in deja:
            return []
        famille = formats.famille_entree(p)
        cibles = formats.sorties_possibles(p)
        preferee = self._reglages.get("cibles", {}).get(famille or "")
        cible = preferee if preferee in cibles else (cibles[0] if cibles else None)
        f = {
            "id": uuid.uuid4().hex[:10], "chemin": str(p), "nom": p.name,
            "ext": formats.extension(p).upper() or "?", "famille": famille,
            "taille": _taille_lisible(p.stat().st_size), "cible": cible, "cibles": cibles,
            "statut": "attente" if famille else "non_pris", "pct": 0, "sortie": None,
            "dossier": formats.dossier_rangement(cible) if cible else None,
            "erreur": None if famille else _("Format .{ext} pas encore pris en charge.", ext=formats.extension(p) or "?"),
        }
        self._fichiers[f["id"]] = f
        self._ordre.append(f["id"])
        deja.add(str(p))
        return [f]

    def choisir_fichiers(self) -> list[dict]:
        if self._fenetre is None:
            return []
        import webview
        mode = getattr(getattr(webview, "FileDialog", None), "OPEN", None) or webview.OPEN_DIALOG
        chemins = self._fenetre.create_file_dialog(mode, allow_multiple=True) or []
        return self.ajouter(list(chemins))

    def definir_cible(self, famille: str, cible: str) -> list[dict]:
        """Change le format de sortie de tous les fichiers en attente d'une même famille."""
        with self._verrou:
            for f in self._fichiers.values():
                if f["famille"] == famille and f["statut"] in ("attente", "erreur") and cible in f["cibles"]:
                    f.update(cible=cible, dossier=formats.dossier_rangement(cible), statut="attente",
                             erreur=None)
        cibles = dict(self._reglages.get("cibles", {}), **{famille: cible})
        self.sauver_reglages({"cibles": cibles})
        return self.etat()["fichiers"]

    def definir_cible_tous(self, cible: str) -> list[dict]:
        """Bouton « Tous » : chaque fichier en attente qui peut aller vers ce format y va."""
        with self._verrou:
            for f in self._fichiers.values():
                if f["statut"] in ("attente", "erreur") and cible in f["cibles"]:
                    f.update(cible=cible, dossier=formats.dossier_rangement(cible), statut="attente", erreur=None)
        return self.etat()["fichiers"]

    def definir_cible_fichier(self, identifiant: str, cible: str) -> dict | None:
        with self._verrou:
            f = self._fichiers.get(identifiant)
            if f and cible in f["cibles"] and f["statut"] != "en_cours":
                f.update(cible=cible, dossier=formats.dossier_rangement(cible), statut="attente",
                         erreur=None, pct=0, sortie=None)
            return self._public(f) if f else None

    def retirer(self, identifiant: str) -> bool:
        with self._verrou:
            f = self._fichiers.get(identifiant)
            if not f or f["statut"] == "en_cours":
                return False
            del self._fichiers[identifiant]
            self._ordre.remove(identifiant)
            return True

    def vider(self) -> int:
        with self._verrou:
            garder = [i for i in self._ordre if self._fichiers[i]["statut"] == "en_cours"]
            retires = len(self._ordre) - len(garder)
            self._fichiers = {i: self._fichiers[i] for i in garder}
            self._ordre = garder
            return retires

    def etat(self) -> dict:
        with self._verrou:
            fichiers = [self._public(self._fichiers[i]) for i in self._ordre]
        return {"fichiers": fichiers, "occupe": bool(self._travail and self._travail.is_alive())}

    # ------------------------------------------------------------ conversion

    def convertir(self, options: dict | None = None) -> int:
        options = options or {}
        self.sauver_reglages({k: options[k] for k in ("qualite", "largeur_max", "retirer_meta", "ouvrir_auto")
                              if k in options})
        opts = Options(qualite=int(self._reglages["qualite"]),
                       largeur_max=int(self._reglages["largeur_max"]) or None,
                       retirer_meta=bool(self._reglages["retirer_meta"]))
        with self._verrou:
            a_faire = [i for i in self._ordre if self._fichiers[i]["statut"] == "attente"]
            if self._travail and self._travail.is_alive():
                return len(a_faire)  # le travail en cours prendra aussi les nouveaux
        self._derniers = []
        self._travail = threading.Thread(target=self._boucle, args=(opts,), daemon=True)
        self._travail.start()
        return len(a_faire)

    def _boucle(self, opts: Options) -> None:
        while True:
            with self._verrou:
                prochain = next((self._fichiers[i] for i in self._ordre
                                 if self._fichiers[i]["statut"] == "attente"), None)
                if prochain is None:
                    break
                prochain.update(statut="en_cours", pct=0, erreur=None)

            def avancer(p: float, f=prochain):
                f["pct"] = round(p * 100)

            try:
                sortie = convertir(prochain["chemin"], prochain["cible"], opts, self._base, avancer)
                with self._verrou:
                    prochain.update(statut="termine", pct=100, sortie=str(sortie))
                    self._derniers.append(sortie)
            except ErreurConversion as exc:
                with self._verrou:
                    prochain.update(statut="erreur", pct=0, erreur=str(exc))
            except Exception as exc:  # filet de sécurité : jamais de plantage de l'appli
                with self._verrou:
                    prochain.update(statut="erreur", pct=0, erreur=_("Erreur inattendue : {erreur}", erreur=exc))

        if self._derniers and self._reglages.get("ouvrir_auto"):
            self.ouvrir_resultats()

    def dossier_resultats(self) -> Path | None:
        """Le dossier où sont arrivés les derniers fichiers (le dossier de l'appli s'ils sont éparpillés)."""
        if not self._derniers:
            return None
        parents = {Path(s).parent for s in self._derniers}
        return parents.pop() if len(parents) == 1 else dossier_appli(self._base)

    def ouvrir_resultats(self) -> bool:
        dossier = self.dossier_resultats()
        return bool(dossier) and self._ouvrir(dossier)

    def assembler_pdf(self) -> dict:
        """Toutes les images de la file (dans l'ordre) -> un seul PDF."""
        with self._verrou:
            images = [self._fichiers[i]["chemin"] for i in self._ordre
                      if self._fichiers[i]["famille"] == "image"]
        try:
            sortie = assembler_pdf(images, self._base)
            return {"ok": True, "sortie": str(sortie)}
        except ErreurConversion as exc:
            return {"ok": False, "erreur": str(exc)}
        except Exception as exc:
            return {"ok": False, "erreur": _("Assemblage impossible : {erreur}", erreur=exc)}

    # ------------------------------------------------------------ explorateur

    def ouvrir_dossier(self, sous_dossier: str | None = None) -> bool:
        dossier = dossier_sortie(sous_dossier, self._base) if sous_dossier in SOUS_DOSSIERS \
            else dossier_appli(self._base)
        return _ouvrir(dossier)

    def afficher_fichier(self, identifiant: str) -> bool:
        f = self._fichiers.get(identifiant)
        if not f or not f["sortie"] or not Path(f["sortie"]).exists():
            return False
        if sys.platform == "win32":
            subprocess.Popen(["explorer", "/select,", f["sortie"]])
            return True
        return _ouvrir(Path(f["sortie"]).parent)


def _ouvrir(chemin: Path) -> bool:
    try:
        if sys.platform == "win32":
            os.startfile(chemin)  # type: ignore[attr-defined]
        elif sys.platform == "darwin":
            subprocess.Popen(["open", str(chemin)])
        else:
            subprocess.Popen(["xdg-open", str(chemin)])
        return True
    except OSError:
        return False
