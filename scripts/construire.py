"""Fabrique l'appli pour le système sur lequel on la lance.

    python scripts/construire.py

Windows : dist/<Appli>-Setup-Windows.exe   (un seul .exe qui s'installe tout seul)
macOS   : dist/<Appli>-macOS-<AppleSilicon|Intel>.dmg
Linux   : dist/<Appli>-Linux.tar.gz   (avec un installer.sh)

Noms sans numéro de version : le lien « releases/latest/download/<fichier> » du README reste valable
à chaque nouvelle version.

Les moteurs (FFmpeg, FFprobe, Pandoc) doivent être dans outils/ :
scripts/telecharger_outils.ps1 (Windows) ou scripts/telecharger_outils.sh (macOS, Linux).
"""

from __future__ import annotations

import os
import platform
import shutil
import subprocess
import sys
import tarfile
from pathlib import Path

RACINE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RACINE))
from mutatio import NOM_APPLI, VERSION  # noqa: E402

SEP = os.pathsep  # ";" sous Windows, ":" ailleurs
DIST = RACINE / "dist"


def pyinstaller() -> None:
    outils = RACINE / "outils"
    manquants = [n for n in ("ffmpeg", "ffprobe", "pandoc", "typst")
                 if not (outils / f"{n}.exe").exists() and not (outils / n).exists()]
    if manquants:
        print(f"Attention : moteurs absents du dossier outils/ : {', '.join(manquants)}")

    icone = RACINE / "assets" / ("logo.ico" if sys.platform == "win32" else "logo.png")
    commande = [sys.executable, "-m", "PyInstaller", "--noconfirm", "--clean", "--windowed",
                "--name", NOM_APPLI, "--icon", str(icone),
                "--add-data", f"{RACINE / 'mutatio' / 'web'}{SEP}mutatio/web",
                "--collect-submodules", "webview",
                "--distpath", str(DIST), "--workpath", str(RACINE / "build"),
                "--specpath", str(RACINE / "build")]
    if sys.platform == "darwin":
        commande += ["--osx-bundle-identifier", f"io.github.mortalhammer92.{NOM_APPLI.lower()}"]
    if outils.is_dir() and any(outils.iterdir()):
        commande += ["--add-data", f"{outils}{SEP}outils"]
    commande.append(str(RACINE / "main.py"))
    print("PyInstaller…")
    subprocess.run(commande, check=True, cwd=RACINE)


def windows() -> Path:
    """Un seul .exe d'installation, comme Pocket Book (sans Inno Setup) :
    l'appli est zippée puis embarquée dans un petit programme qui l'installe."""
    archive = RACINE / "build" / "app.zip"
    archive.unlink(missing_ok=True)
    print("Compression de l'appli…")
    shutil.make_archive(str(archive.with_suffix("")), "zip", DIST / NOM_APPLI)
    nom = f"{NOM_APPLI}-Setup-Windows"
    page = RACINE / "installeur" / "page"
    print("Installeur…")
    subprocess.run([sys.executable, "-m", "PyInstaller", "--noconfirm", "--onefile", "--windowed",
                    "--name", nom, "--icon", str(RACINE / "assets" / "logo.ico"),
                    "--add-data", f"{archive}{SEP}.",
                    "--add-data", f"{page}{SEP}page",
                    "--collect-submodules", "webview",
                    "--paths", str(RACINE),
                    "--distpath", str(DIST), "--workpath", str(RACINE / "build" / "installeur"),
                    "--specpath", str(RACINE / "build"),
                    str(RACINE / "installeur" / "installeur_windows.py")], check=True, cwd=RACINE)
    return DIST / f"{nom}.exe"


def macos() -> Path:
    archi = "AppleSilicon" if platform.machine() == "arm64" else "Intel"
    dmg = DIST / f"{NOM_APPLI}-macOS-{archi}.dmg"
    dmg.unlink(missing_ok=True)
    # Une image disque avec l'appli et un raccourci vers Applications : on glisse l'un sur l'autre
    contenu = RACINE / "build" / "dmg"
    shutil.rmtree(contenu, ignore_errors=True)
    contenu.mkdir(parents=True)
    shutil.copytree(DIST / f"{NOM_APPLI}.app", contenu / f"{NOM_APPLI}.app", symlinks=True)
    (contenu / "Applications").symlink_to("/Applications")
    print("Image disque…")
    subprocess.run(["hdiutil", "create", "-volname", NOM_APPLI, "-srcfolder", str(contenu),
                    "-ov", "-format", "UDZO", str(dmg)], check=True)
    return dmg


def linux() -> Path:
    dossier = DIST / NOM_APPLI
    shutil.copy2(RACINE / "assets" / "logo.png", dossier / "logo.png")
    installer = dossier / "installer.sh"
    shutil.copy2(RACINE / "installeur" / "linux" / "installer.sh", installer)
    installer.chmod(0o755)
    archive = DIST / f"{NOM_APPLI}-Linux.tar.gz"
    print("Archive…")
    with tarfile.open(archive, "w:gz") as t:
        t.add(dossier, arcname=NOM_APPLI)
    return archive


def main() -> int:
    pyinstaller()
    if sys.platform == "win32":
        resultat = windows()
    elif sys.platform == "darwin":
        resultat = macos()
    else:
        resultat = linux()
    if resultat:
        print(f"Prêt : {resultat.relative_to(RACINE)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
