"""Installation et désinstallation sous Windows, sans Inno Setup (même principe que Pocket Book).

- L'installeur (installeur/installeur_windows.py) décompresse l'appli dans
  %LOCALAPPDATA%\\Programs\\<Appli>, crée les raccourcis (Bureau + menu Démarrer)
  et inscrit l'appli dans Paramètres > Applications.
- L'appli installée se désinstalle elle-même : <Appli>.exe --desinstaller
Aucun droit administrateur n'est nécessaire : tout se passe dans le profil de l'utilisateur.
"""

from __future__ import annotations

import os
import shutil
import subprocess
import sys
import zipfile
from datetime import datetime
from pathlib import Path
from typing import Callable

from . import NOM_APPLI, VERSION

EDITEUR = "Louis Hautefort-Ferber"
CLE_DESINSTALLATION = rf"Software\Microsoft\Windows\CurrentVersion\Uninstall\{NOM_APPLI}"
SANS_FENETRE = 0x08000000  # CREATE_NO_WINDOW


def dossier_special(numero: int, secours: Path) -> Path:
    """Dossier Windows : Bureau = 0x10, Programmes du menu Démarrer = 0x02."""
    try:
        import ctypes
        from ctypes import wintypes
        tampon = ctypes.create_unicode_buffer(wintypes.MAX_PATH)
        if ctypes.windll.shell32.SHGetFolderPathW(None, numero, None, 0, tampon) == 0:
            return Path(tampon.value)
    except Exception:
        pass
    return secours


def chemins() -> dict[str, Path]:
    base = Path(os.environ.get("LOCALAPPDATA") or (Path.home() / "AppData" / "Local"))
    dossier = base / "Programs" / NOM_APPLI
    return {
        "dossier": dossier,
        "exe": dossier / f"{NOM_APPLI}.exe",
        "bureau": dossier_special(0x10, Path.home() / "Desktop") / f"{NOM_APPLI}.lnk",
        "menu": dossier_special(0x02, Path.home()) / f"{NOM_APPLI}.lnk",
    }


def deja_installe() -> bool:
    return chemins()["exe"].exists()


# ------------------------------------------------------------------ copie des fichiers

def decompresser(archive: Path, destination: Path, progression: Callable[[float], None] | None = None) -> None:
    """Décompresse l'appli dans `destination`, en remplaçant une version précédente.

    On décompresse d'abord à côté (dossier .nouveau), puis on échange : si quelque chose échoue,
    l'ancienne version reste intacte. Lève PermissionError si l'appli est encore ouverte.
    """
    progression = progression or (lambda _p: None)
    nouveau = destination.with_name(destination.name + ".nouveau")
    ancien = destination.with_name(destination.name + ".ancien")
    shutil.rmtree(nouveau, ignore_errors=True)
    shutil.rmtree(ancien, ignore_errors=True)
    nouveau.mkdir(parents=True)
    with zipfile.ZipFile(archive) as z:
        membres = z.infolist()
        racine = nouveau.resolve()
        for i, membre in enumerate(membres, 1):
            if not (nouveau / membre.filename).resolve().is_relative_to(racine):
                raise ValueError(f"Chemin invalide dans l'archive : {membre.filename}")
            z.extract(membre, nouveau)
            if i % 25 == 0 or i == len(membres):
                progression(i / len(membres))
    if destination.exists():
        destination.rename(ancien)  # PermissionError ici si l'appli est ouverte
    nouveau.rename(destination)
    shutil.rmtree(ancien, ignore_errors=True)


def taille_ko(dossier: Path) -> int:
    return max(1, sum(f.stat().st_size for f in dossier.rglob("*") if f.is_file()) // 1024)


# ------------------------------------------------------------------ raccourcis et registre

def creer_raccourci(lien: Path, cible: Path) -> None:
    """Raccourci .lnk, créé par l'outil intégré à Windows (WScript.Shell)."""
    lien.parent.mkdir(parents=True, exist_ok=True)
    script = ("$r = (New-Object -ComObject WScript.Shell).CreateShortcut($env:LIEN_MUTATIO);"
              "$r.TargetPath = $env:CIBLE_MUTATIO;"
              "$r.WorkingDirectory = Split-Path $env:CIBLE_MUTATIO;"
              "$r.IconLocation = $env:CIBLE_MUTATIO + ',0';"
              f"$r.Description = '{NOM_APPLI}';"
              "$r.Save()")
    env = dict(os.environ, LIEN_MUTATIO=str(lien), CIBLE_MUTATIO=str(cible))
    subprocess.run(["powershell", "-NoProfile", "-NonInteractive", "-ExecutionPolicy", "Bypass",
                    "-Command", script], env=env, check=True, timeout=30, creationflags=SANS_FENETRE)


def inscrire_dans_windows(exe: Path) -> None:
    """Fait apparaître l'appli dans Paramètres > Applications, avec un bouton Désinstaller."""
    import winreg
    with winreg.CreateKey(winreg.HKEY_CURRENT_USER, CLE_DESINSTALLATION) as cle:
        for nom, valeur in {
            "DisplayName": NOM_APPLI,
            "DisplayVersion": VERSION,
            "Publisher": EDITEUR,
            "DisplayIcon": f"{exe},0",
            "InstallLocation": str(exe.parent),
            "UninstallString": f'"{exe}" --desinstaller',
            "InstallDate": datetime.now().strftime("%Y%m%d"),
        }.items():
            winreg.SetValueEx(cle, nom, 0, winreg.REG_SZ, valeur)
        for nom, valeur in (("NoModify", 1), ("NoRepair", 1), ("EstimatedSize", taille_ko(exe.parent))):
            winreg.SetValueEx(cle, nom, 0, winreg.REG_DWORD, valeur)


def installer(archive: Path, progression: Callable[[float], None] | None = None) -> Path:
    """Installation complète. Renvoie le chemin du programme installé."""
    c = chemins()
    decompresser(archive, c["dossier"], progression)
    for lien in (c["menu"], c["bureau"]):
        try:
            creer_raccourci(lien, c["exe"])
        except Exception:
            pass  # un raccourci manquant n'empêche pas l'appli de marcher
    try:
        inscrire_dans_windows(c["exe"])
    except Exception:
        pass
    return c["exe"]


# ------------------------------------------------------------------ désinstallation

def desinstaller() -> None:
    """Retire raccourcis, inscription et programme. Les fichiers convertis ne sont jamais touchés."""
    c = chemins()
    for lien in (c["bureau"], c["menu"]):
        try:
            lien.unlink(missing_ok=True)
        except OSError:
            pass
    try:
        import winreg
        winreg.DeleteKey(winreg.HKEY_CURRENT_USER, CLE_DESINSTALLATION)
    except (OSError, ImportError):
        pass
    # Le programme est en train de tourner : son dossier est effacé quelques secondes après sa fermeture.
    subprocess.Popen(f'cmd /c ping 127.0.0.1 -n 4 > nul & rmdir /s /q "{c["dossier"]}"',
                     creationflags=SANS_FENETRE, cwd=str(Path.home()))


def boite(message: str, titre: str = NOM_APPLI, question: bool = False, prudente: bool = False) -> bool:
    """Boîte de dialogue native de Windows (aucune dépendance). Renvoie True pour Oui/OK.

    prudente : question avec une icône d'avertissement et « Non » sélectionné par défaut.
    """
    import ctypes
    if prudente:
        style = 0x04 | 0x30 | 0x100  # MB_YESNO | MB_ICONWARNING | MB_DEFBUTTON2
    else:
        style = (0x04 | 0x20) if question else 0x40  # MB_YESNO|MB_ICONQUESTION, sinon MB_ICONINFORMATION
    return ctypes.windll.user32.MessageBoxW(None, message, titre, style | 0x10000) in (1, 6)


def contient_des_fichiers(dossier: Path) -> bool:
    return dossier.is_dir() and any(f.is_file() for f in dossier.rglob("*"))


def nettoyer_dossier_converti(dossier: Path, demander: Callable[[Path], bool]) -> bool:
    """Téléchargements/<Appli> : supprimé d'office s'il est vide, sinon seulement si l'utilisateur accepte.

    Renvoie True si le dossier a été supprimé.
    """
    if not dossier.is_dir():
        return False
    if contient_des_fichiers(dossier) and not demander(dossier):
        return False
    shutil.rmtree(dossier, ignore_errors=True)
    return not dossier.exists()


def desinstaller_si_demande() -> bool:
    """À appeler au démarrage. Renvoie True si l'appli doit s'arrêter (désinstallation)."""
    if "--desinstaller" not in sys.argv or sys.platform != "win32":
        return False
    from .dossiers import dossier_telechargements
    from .langues import _
    if not boite(_("Désinstaller {nom} ?", nom=NOM_APPLI), question=True):
        return True
    convertis = dossier_telechargements() / NOM_APPLI
    nettoyer_dossier_converti(convertis, lambda d: boite(
        _("Supprimer aussi tes fichiers convertis ?\n\n{chemin}\n\nIls seront effacés définitivement.",
          chemin=d), prudente=True))
    # Réglages (langue, thème…) : inutiles sans l'appli
    reglages = Path(os.environ.get("LOCALAPPDATA") or (Path.home() / "AppData" / "Local")) / NOM_APPLI
    shutil.rmtree(reglages, ignore_errors=True)
    desinstaller()
    boite(_("{nom} a été désinstallé.", nom=NOM_APPLI))
    return True
