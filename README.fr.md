<p align="center">
  <img src="assets/logo.png" width="128" alt="Logo de Mutatio">
</p>

<h1 align="center">Mutatio</h1>

<p align="center">
  <b>Un convertisseur de fichiers gratuit et hors ligne — images, audio, vidéo, documents, PDF. Sans pub, sans envoi, sans compte.</b><br>
  Windows · macOS · Linux — Français · English · Español · Deutsch · Italiano
</p>

<p align="center">
  <a href="https://github.com/MortalHammer92/Mutatio/actions/workflows/tests.yml"><img src="https://github.com/MortalHammer92/Mutatio/actions/workflows/tests.yml/badge.svg" alt="Tests"></a>
  <a href="https://github.com/MortalHammer92/Mutatio/releases/latest"><img src="https://img.shields.io/github/v/release/MortalHammer92/Mutatio" alt="Version"></a>
  <a href="LICENSE"><img src="https://img.shields.io/github/license/MortalHammer92/Mutatio" alt="Licence"></a>
</p>

<p align="center">
  <a href="../../releases/latest">Télécharger</a> ·
  <a href="#installation">Installer</a> ·
  <a href="#formats-pris-en-charge">Formats</a> ·
  <a href="README.md">Read in English</a>
</p>

<p align="center">
  <a href="https://github.com/MortalHammer92/Mutatio/releases/latest/download/Mutatio-Setup-Windows.exe"><img src="https://img.shields.io/badge/T%C3%A9l%C3%A9charger-Windows-0078D6?style=for-the-badge&logo=windows&logoColor=white" alt="Télécharger pour Windows"></a>
  <a href="https://github.com/MortalHammer92/Mutatio/releases/latest/download/Mutatio-macOS-AppleSilicon.dmg"><img src="https://img.shields.io/badge/T%C3%A9l%C3%A9charger-macOS%20(Apple%20Silicon)-000000?style=for-the-badge&logo=apple&logoColor=white" alt="Télécharger pour macOS Apple Silicon"></a>
  <a href="https://github.com/MortalHammer92/Mutatio/releases/latest/download/Mutatio-macOS-Intel.dmg"><img src="https://img.shields.io/badge/T%C3%A9l%C3%A9charger-macOS%20(Intel)-555555?style=for-the-badge&logo=apple&logoColor=white" alt="Télécharger pour macOS Intel"></a>
  <a href="https://github.com/MortalHammer92/Mutatio/releases/latest/download/Mutatio-Linux.tar.gz"><img src="https://img.shields.io/badge/T%C3%A9l%C3%A9charger-Linux-FCC624?style=for-the-badge&logo=linux&logoColor=black" alt="Télécharger pour Linux"></a>
</p>

---

**Mutatio** est un **convertisseur de fichiers hors ligne**, gratuit et open source, pour
**Windows, macOS et Linux**. Glisse n'importe quel fichier — une photo, une musique, une vidéo,
un document Word, un PDF —, choisis le format voulu, et le résultat arrive dans un dossier bien
rangé. **Rien n'est jamais envoyé sur internet** : chaque conversion se fait sur ton ordinateur.

<p align="center"><img src="docs/screenshot.png" width="860" alt="Fenêtre de Mutatio : zone de dépôt, file d'attente et choix du format"></p>

## Pourquoi

Les convertisseurs en ligne sont partout, et la plupart ont les mêmes défauts : des publicités,
des limites de taille, des inscriptions, et tes fichiers privés envoyés sur le serveur de quelqu'un
d'autre. Mutatio fait le même travail **sans internet**, dans une seule fenêtre simple.

*Mutatio* veut dire *changement* en latin.

- **100 % hors ligne.** Tes fichiers ne quittent jamais ton ordinateur. Aucun pistage, aucune télémétrie.
- **Sans pub, sans compte, sans limite.** Autant de fichiers que tu veux, aussi gros que tu veux.
- **Universel.** 81 formats dans une seule appli, détectés automatiquement.
- **Rangé d'office.** Les résultats arrivent dans `Téléchargements/Mutatio/Images`, `Documents`,
  `Vidéos`, `Audio` et `Autres`. Les dossiers sont recréés si tu les supprimes, et aucun fichier
  existant n'est écrasé (`photo.webp`, `photo (2).webp`…).

## Fonctionnalités

- **Glisser-déposer** des fichiers ou des dossiers entiers, ou les choisir avec un bouton.
- **File d'attente mélangée** — une photo, une vidéo et un document d'un coup, chacun dans son format.
- **Bouton « Tous »** — tout convertir dans le même format en un clic.
- **Curseur de qualité** et **largeur maximale** pour les images et vidéos (idéal pour un mail ou le web).
- **Vie privée** — retire la position GPS et les infos de l'appareil photo (EXIF).
- **Outils PDF** — documents vers PDF, PDF vers images (une par page) ou vers texte,
  et **plusieurs images réunies en un seul PDF** (parfait pour des pages scannées).
- **Ouverture automatique du dossier** à la fin de la conversion.
- **Thèmes sombre et clair**, **5 langues** détectées automatiquement.
- **Vrai installeur** — raccourci sur le Bureau, menu Démarrer, désinstallation propre depuis les Paramètres de Windows.

## Formats pris en charge

| Catégorie | Lit | Produit |
|---|---|---|
| **Images** | PNG, JPG/JPEG, WebP, GIF (animés aussi), BMP, TIFF, ICO, AVIF, **HEIC/HEIF** (photos d'iPhone), TGA, PSD, DDS… | WebP, PNG, JPG, AVIF, GIF, BMP, TIFF, ICO, PDF |
| **Audio** | MP3, WAV, FLAC, OGG, Opus, M4A, AAC, WMA, AIFF, AC3, AMR… | MP3, M4A, FLAC, WAV, OGG, Opus, AIFF |
| **Vidéo** | MP4, MOV, MKV, AVI, WebM, WMV, FLV, MPG, 3GP, TS… | MP4, WebM, MKV, MOV, AVI, GIF animé, ou seulement le son (MP3, M4A, WAV, FLAC) |
| **Documents** | Markdown, TXT, HTML, DOCX, ODT, EPUB, RTF, LaTeX, RST, Org, Jupyter | DOCX, **PDF**, ODT, HTML, MD, TXT, EPUB, RTF, LaTeX, RST |
| **PDF** | PDF | PNG, JPG, WebP (une image par page), TXT |
| **Données** | CSV, TSV, JSON | JSON, CSV, TSV |
| **Archives** | ZIP, TAR, TAR.GZ, TAR.BZ2, TAR.XZ | ZIP, TAR.GZ, TAR.XZ, TAR |
| **Sous-titres** | SRT, VTT, ASS | SRT, VTT, ASS |

Conversions courantes : **HEIC en JPG**, **MOV en MP4**, **vidéo en GIF**, **MP4 en MP3**,
**PNG en WebP**, **Word en PDF**, **PDF en JPG**, **FLAC en MP3**, **images en PDF**, **SRT en VTT**.

## Installation

**Clique sur le fichier de ton ordinateur** — il se télécharge directement, tout est inclus.
Toutes les versions : [dernière version](../../releases/latest).

| Système | Fichier | Comment l'installer |
|---|---|---|
| **Windows** 10/11 (64 bits) | [**`Mutatio-Setup-Windows.exe`**](https://github.com/MortalHammer92/Mutatio/releases/latest/download/Mutatio-Setup-Windows.exe) | Double-clic → **Installer**. Une icône *Mutatio* apparaît sur le Bureau et dans le menu Démarrer. Pas besoin d'être administrateur. |
| **macOS** (Apple Silicon) | [**`Mutatio-macOS-AppleSilicon.dmg`**](https://github.com/MortalHammer92/Mutatio/releases/latest/download/Mutatio-macOS-AppleSilicon.dmg) | Ouvre-le et glisse **Mutatio** dans *Applications*. |
| **macOS** (Intel) | [**`Mutatio-macOS-Intel.dmg`**](https://github.com/MortalHammer92/Mutatio/releases/latest/download/Mutatio-macOS-Intel.dmg) | Pareil. |
| **Linux** (x86_64) | [**`Mutatio-Linux.tar.gz`**](https://github.com/MortalHammer92/Mutatio/releases/latest/download/Mutatio-Linux.tar.gz) | Décompresse, puis lance `./installer.sh` (sans sudo). Mutatio arrive dans le menu des applications et sur le Bureau. |

**Avertissements au premier lancement.** L'appli est gratuite et n'est pas signée avec un
certificat payant, donc le système prévient la première fois :

- **Windows** — *« Windows a protégé votre ordinateur »* : clique sur **Informations complémentaires → Exécuter quand même**.
- **macOS** — *« Impossible d'ouvrir Mutatio »* : ouvre **Réglages Système → Confidentialité et sécurité**,
  descends et clique sur **Ouvrir quand même** (une seule fois).

L'installeur Windows pèse environ 240 Mo car les moteurs de conversion sont inclus :
sa fenêtre peut mettre quelques secondes à apparaître.

**Désinstaller** — Windows : *Paramètres → Applications → Mutatio → Désinstaller* (tu choisis de
garder ou non tes fichiers convertis). macOS : glisse l'appli dans la Corbeille.
Linux : `~/.local/share/Mutatio/installer.sh --desinstaller`.

## Lancer depuis le code source

Nécessite **Python 3.10+**.

```bash
git clone https://github.com/MortalHammer92/Mutatio.git
cd Mutatio
python -m pip install -r requirements-dev.txt
# moteurs de conversion (FFmpeg, Pandoc, Typst) dans ./outils
powershell -File scripts/telecharger_outils.ps1    # Windows
bash scripts/telecharger_outils.sh                 # macOS / Linux
python main.py
```

Lancer les tests : `python -m pytest` (de vraies conversions sur de vrais fichiers, plus de 70 tests).

L'interface s'ouvre aussi dans un simple navigateur (`mutatio/web/index.html`) avec des fichiers de démo.

### Fabriquer les installeurs

- **Automatiquement** — pousse un tag de version : GitHub Actions teste sur Windows, macOS et Linux,
  fabrique les quatre installeurs et publie une version :
  ```bash
  git tag v1.0.0 && git push origin v1.0.0
  ```
- **Sur ton PC** — `scripts\build_windows.bat` sous Windows, `bash scripts/build_unix.sh` sous macOS/Linux.
  Première publication sur GitHub : `scripts\publier_github.bat`.

## Comment ça marche

Mutatio est une appli Python avec une interface HTML/CSS affichée par [pywebview](https://pywebview.flowrl.com/).
Elle s'appuie sur des moteurs open source éprouvés, qui tournent tous sur ton ordinateur :

| Moteur | Sert à |
|---|---|
| [Pillow](https://python-pillow.org) + [pillow-heif](https://github.com/bigcat88/pillow_heif) | images, photos HEIC, icônes |
| [FFmpeg](https://ffmpeg.org) | audio, vidéo, GIF, sous-titres |
| [Pandoc](https://pandoc.org) + [Typst](https://typst.app) | documents, et documents vers PDF |
| [pypdfium2](https://github.com/pypdfium2-team/pypdfium2) | lecture des PDF |
| Bibliothèque standard de Python | CSV/JSON, archives ZIP/TAR |

## Organisation du projet

```
main.py                    ouvre la fenêtre, reçoit les fichiers déposés
mutatio/
  __init__.py              nom et version de l'appli
  formats.py               ce qui se lit, ce qui se produit, où ranger le résultat
  moteur.py                les conversions elles-mêmes
  api.py                   pont entre l'interface et le moteur (file d'attente en arrière-plan)
  dossiers.py              dossiers Téléchargements/Mutatio/…, recréés au besoin
  installation.py          installation/désinstallation Windows (raccourcis, Paramètres › Applications)
  langues.py               traductions des messages et des noms de dossiers
  web/                     interface (HTML/CSS/JS, thèmes sombre et clair, langues.js)
installeur/                fenêtre d'installation Windows et script Linux
tests/                     tests pytest : vraies conversions, API, traductions, installeur
scripts/                   téléchargement des moteurs, fabrication, publication
.github/workflows/         tests sur 3 systèmes + fabrication des versions
```

Le code est écrit en français (variables et commentaires) ; l'interface est traduite en 5 langues.
`tests/test_langues.py` signale toute phrase sans traduction.

## Questions fréquentes

**Mutatio est-il gratuit ?** Oui, gratuit et open source (GPL-3.0), sans pub et sans version payante.

**Est-ce qu'il envoie mes fichiers quelque part ?** Non. Mutatio fonctionne entièrement hors ligne :
les fichiers sont convertis sur ton ordinateur et ne sont jamais envoyés.

**Peut-il convertir les photos d'iPhone (HEIC) en JPG ?** Oui, et aussi en WebP, PNG, AVIF ou PDF.

**Peut-il convertir un Word en PDF sans Microsoft Office ?** Oui : DOCX, ODT, Markdown, HTML et
d'autres documents peuvent être convertis en PDF.

**Y a-t-il une limite de taille ?** Non. La seule limite est la place sur ton disque.

**Où sont mes fichiers convertis ?** Dans ton dossier *Téléchargements*, sous *Mutatio*, rangés par
type. Le panneau *Paramètres* affiche le chemin exact.

**Quelles langues sont disponibles ?** Français, anglais, espagnol, allemand et italien.

## Licence

[GPL-3.0](LICENSE) — créé par **Louis** ([@MortalHammer92](https://github.com/MortalHammer92)).
Mutatio inclut FFmpeg (GPL), Pandoc (GPL) et Typst (Apache-2.0) ; leurs licences sont livrées avec l'appli.
