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
  <a href="https://mortalhammer92.github.io/Mutatio/"><b>Essayer en ligne</b></a> ·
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

**Essaie-le sans rien installer : [mortalhammer92.github.io/Mutatio](https://mortalhammer92.github.io/Mutatio/)**. La version en ligne
est la même appli, qui tourne dans ton navigateur : tes fichiers n'en sortent jamais, mais la
conversion est plus lente que dans l'appli de bureau.

<p align="center"><img src="docs/screenshot.png" width="860" alt="Fenêtre de Mutatio : zone de dépôt, file d'attente et choix du format"></p>

## Pourquoi

Les convertisseurs en ligne sont partout, et la plupart ont les mêmes défauts : des publicités,
des limites de taille, des inscriptions, et tes fichiers privés envoyés sur le serveur de quelqu'un
d'autre. Mutatio fait le même travail **sans internet**, dans une seule fenêtre simple.

*Mutatio* veut dire *changement* en latin.

- **100 % hors ligne.** Tes fichiers ne quittent jamais ton ordinateur. Aucun pistage, aucune télémétrie.
- **Sans pub, sans compte, sans limite.** Autant de fichiers que tu veux, aussi gros que tu veux.
- **Universel.** 147 formats dans une seule appli, détectés automatiquement.
- **Rangé d'office.** Les résultats arrivent dans `Téléchargements/Mutatio/Images`, `Documents`,
  `Vidéos`, `Audio` et `Autres`. Les dossiers sont recréés si tu les supprimes, et aucun fichier
  existant n'est écrasé (`photo.webp`, `photo (2).webp`…).

## Fonctionnalités

- **Glisser-déposer** des fichiers ou des dossiers entiers, ou les choisir avec un bouton.
- **File d'attente mélangée** — une photo, une vidéo et un document d'un coup, chacun dans son format.
- **Bouton « Tous »** — tout convertir dans le même format en un clic.
- **Curseur de qualité** et **largeur maximale** pour les images et vidéos (idéal pour un mail ou le web).
- **Vie privée** — retire la position GPS et les infos de l'appareil photo (EXIF).
- **Outils PDF** — documents vers PDF, **PDF vers Word modifiable** (textes, tableaux et images
  reconstruits), PDF vers images (une par page), SVG ou texte, et **plusieurs images réunies en un
  seul PDF** (parfait pour des pages scannées).
- **Bonus vidéo** — capture d'une image, extraction des sous-titres intégrés, son seul.
- **Tableurs et données** — CSV, Excel, LibreOffice Calc, JSON, XML, YAML et TOML, dans tous les sens.
- **Ouverture automatique du dossier** à la fin de la conversion.
- **Thèmes sombre et clair**, **5 langues** détectées automatiquement.
- **Vrai installeur** — raccourci sur le Bureau, menu Démarrer, désinstallation propre depuis les Paramètres de Windows.

## Formats pris en charge

| Catégorie | Lit | Produit |
|---|---|---|
| **Images** | PNG, JPG/JPEG, WebP, GIF (animés aussi), BMP, TIFF, ICO, AVIF, **HEIC/HEIF** (photos d'iPhone), **SVG**, **RAW d'appareil photo** (DNG, CR2, CR3, NEF, ARW, ORF, RW2, RAF…), JPEG 2000, ICNS, TGA, QOI, PSD, DDS, PCX… | WebP, PNG, JPG, AVIF, HEIC, GIF, BMP, TIFF, ICO, ICNS, JPEG 2000, TGA, QOI, PDF |
| **Audio** | MP3, WAV, FLAC, OGG, Opus, M4A, AAC, WMA, AIFF, AC3, AMR, WavPack, APE, DSF, TTA, M4B… | MP3, M4A, AAC, FLAC, WAV, OGG, Opus, AIFF, WMA, AC3, WavPack, CAF (Apple Lossless), M4R (sonnerie d'iPhone), MP2 |
| **Vidéo** | MP4, MOV, MKV, AVI, WebM, WMV, FLV, MPG, 3GP, TS, M2TS, VOB, MXF, RMVB… | MP4, WebM, MKV, MOV, AVI, M4V, WMV, FLV, MPG, TS, 3GP, OGV, GIF/WebP animés, seulement le son (MP3, M4A, AAC, OGG, Opus, WAV, FLAC), une capture (JPG, PNG), les sous-titres (SRT) |
| **Documents** | Markdown, TXT, HTML, DOCX, ODT, EPUB, RTF, LaTeX, RST, Org, Jupyter, FB2, OPML, Typst, DocBook, MediaWiki, Textile… | DOCX, **PDF**, ODT, HTML, MD, TXT, EPUB, RTF, **PowerPoint (PPTX)**, LaTeX, RST, AsciiDoc, Org, Typst, FB2, Jupyter, MediaWiki, DocBook |
| **PDF** | PDF | **DOCX (modifiable)**, ODT, RTF, HTML, MD, TXT, EPUB, PNG, JPG, WebP, TIFF, SVG (une image par page) |
| **Données** | CSV, TSV, JSON, JSON Lines, **Excel (XLSX)**, **LibreOffice Calc (ODS)**, XML, YAML, TOML | XLSX, ODS, CSV, TSV, JSON, JSON Lines, XML, YAML, TOML, tableau HTML, tableau Markdown |
| **Archives** | ZIP, **7Z**, TAR, TAR.GZ, TAR.BZ2, TAR.XZ, fichiers GZ/BZ2/XZ seuls | ZIP, 7Z, TAR.GZ, TAR.XZ, TAR.BZ2, TAR |
| **Sous-titres** | SRT, VTT, ASS, SSA, SUB, SMI, LRC | SRT, VTT, ASS, TTML, LRC, texte brut |
| **Polices** | TTF, OTF, WOFF, WOFF2 | WOFF2, WOFF, TTF, OTF |

Conversions courantes : **HEIC en JPG**, **PDF en Word**, **MOV en MP4**, **vidéo en GIF**, **MP4 en MP3**,
**PNG en WebP**, **Word en PDF**, **PDF en JPG**, **CSV en Excel**, **RAW en JPG**, **SVG en PNG**,
**FLAC en MP3**, **images en PDF**, **SRT en VTT**, **TTF en WOFF2**.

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

L'installeur Windows est volumineux (quelques centaines de Mo) car tous les moteurs de conversion sont inclus :
sa fenêtre peut mettre quelques secondes à apparaître.

**Désinstaller** — Windows : *Paramètres → Applications → Mutatio → Désinstaller* (tu choisis de
garder ou non tes fichiers convertis). macOS : glisse l'appli dans la Corbeille.
Linux : `~/.local/share/Mutatio/installer.sh --uninstall`.

## Lancer depuis le code source

Nécessite **Python 3.10+**.

```bash
git clone https://github.com/MortalHammer92/Mutatio.git
cd Mutatio
python -m pip install -r requirements-dev.txt
# moteurs de conversion (FFmpeg, Pandoc, Typst) dans ./tools
powershell -File scripts/download_tools.ps1    # Windows
bash scripts/download_tools.sh                 # macOS / Linux
python main.py
```

Lancer les tests : `python -m pytest` (de vraies conversions sur de vrais fichiers, plus de 130 tests).

L'interface s'ouvre aussi dans un simple navigateur (`mutatio/web/index.html`) avec des fichiers de démo.

### Version en ligne

Le site dans `docs/` est l'appli elle-même : la même interface et le même moteur Python, exécuté dans
le navigateur par [Pyodide](https://pyodide.org), avec [ffmpeg.wasm](https://ffmpegwasm.netlify.app),
[pandoc.wasm](https://github.com/pandoc/pandoc-wasm), [typst.ts](https://github.com/Myriad-Dreamin/typst.ts),
[PDF.js](https://mozilla.github.io/pdf.js/), [MuPDF](https://mupdf.com) et [7z-wasm](https://github.com/use-strict/7z-wasm)
chargés à la demande. Toutes les conversions marchent en ligne, sauf les photos RAW d'appareil photo (appli de bureau uniquement). Reconstruis-le après une modification de l'appli : `python scripts/build_website.py`
(un test échoue si tu oublies).

### Fabriquer les installeurs

- **Automatiquement** — pousse un tag de version : GitHub Actions teste sur Windows, macOS et Linux,
  fabrique les quatre installeurs et publie une version :
  ```bash
  git tag v1.0.0 && git push origin v1.0.0
  ```
- **Sur ton PC** — `scripts\build_windows.bat` sous Windows, `bash scripts/build_unix.sh` sous macOS/Linux.
  Première publication sur GitHub : `scripts\publish_github.bat`.

## Comment ça marche

Mutatio est une appli Python avec une interface HTML/CSS affichée par [pywebview](https://pywebview.flowrl.com/).
Elle s'appuie sur des moteurs open source éprouvés, qui tournent tous sur ton ordinateur :

| Moteur | Sert à |
|---|---|
| [Pillow](https://python-pillow.org) + [pillow-heif](https://github.com/bigcat88/pillow_heif) | images, photos HEIC, icônes |
| [FFmpeg](https://ffmpeg.org) | audio, vidéo, GIF, sous-titres |
| [Pandoc](https://pandoc.org) + [Typst](https://typst.app) | documents, et documents vers PDF |
| [rawpy](https://github.com/letmaik/rawpy) (LibRaw) | photos RAW d'appareil photo |
| [pypdfium2](https://github.com/pypdfium2-team/pypdfium2) | lecture et affichage des PDF |
| [pdf2docx](https://github.com/ArtifexSoftware/pdf2docx) + [PyMuPDF](https://pymupdf.readthedocs.io) | PDF vers Word modifiable, rendu PDF/SVG |
| [openpyxl](https://openpyxl.readthedocs.io), [odfpy](https://github.com/eea/odfpy), [PyYAML](https://pyyaml.org) | fichiers Excel, LibreOffice Calc et YAML |
| [py7zr](https://github.com/miurahr/py7zr) | archives 7z |
| [fontTools](https://github.com/fonttools/fonttools) + [Brotli](https://github.com/google/brotli) | polices (TTF, OTF, WOFF, WOFF2) |
| Bibliothèque standard de Python | CSV/JSON/XML/TOML, archives ZIP/TAR |

## Organisation du projet

```
main.py                    ouvre la fenêtre, reçoit les fichiers déposés
mutatio/
  __init__.py              nom et version de l'appli
  formats.py               ce qui se lit, ce qui se produit, où ranger le résultat
  engine.py                les conversions elles-mêmes
  api.py                   pont entre l'interface et le moteur (file d'attente en arrière-plan)
  folders.py               dossiers Téléchargements/Mutatio/…, recréés au besoin
  tools.py                 trouve et lance FFmpeg, Pandoc et Typst
  install.py               installation/désinstallation Windows (raccourcis, Paramètres › Applications)
  i18n.py                  traductions des messages et des noms de dossiers
  web/                     interface (HTML/CSS/JS, thèmes sombre et clair, translations.js)
  web_bridge.py            permet à la version en ligne d'utiliser ce même moteur dans le navigateur
installer/                 fenêtre d'installation Windows et script Linux
website/                   parties propres au site : moteurs pour navigateur (FFmpeg, Pandoc, Typst, PDF.js, MuPDF, 7-Zip), bandeau
docs/                      la version en ligne, fabriquée par scripts/build_website.py (GitHub Pages)
tests/                     tests pytest : vraies conversions, API, traductions, installeur
scripts/                   téléchargement des moteurs, fabrication, publication
.github/workflows/         tests sur 3 systèmes + fabrication des versions
```

Le code est écrit en anglais ; l'interface est traduite en 5 langues (anglais, français,
espagnol, allemand, italien). `tests/test_translations.py` signale toute phrase sans traduction.

## Questions fréquentes

**Mutatio est-il gratuit ?** Oui, gratuit et open source (GPL-3.0), sans pub et sans version payante.

**Est-ce qu'il envoie mes fichiers quelque part ?** Non. Mutatio fonctionne entièrement hors ligne :
les fichiers sont convertis sur ton ordinateur et ne sont jamais envoyés.

**Peut-il convertir les photos d'iPhone (HEIC) en JPG ?** Oui, et aussi en WebP, PNG, AVIF ou PDF.

**Peut-il convertir un Word en PDF sans Microsoft Office ?** Oui : DOCX, ODT, Markdown, HTML et
d'autres documents peuvent être convertis en PDF. Pour les fichiers Word, ODT et RTF, si Microsoft Word
ou [LibreOffice](https://fr.libreoffice.org) (gratuit) est installé, Mutatio s'en sert pour que le PDF soit
identique au document (couleurs, polices, sauts de page) ; sans eux, la mise en page est simplifiée.

**Peut-il transformer un PDF en document Word modifiable ?** Oui. Textes, tableaux et images sont
reconstruits dans un DOCX modifiable (ou ODT, RTF, HTML, Markdown, EPUB). Un PDF scanné n'est qu'une
photo de pages : son texte ne peut pas être récupéré.

**Y a-t-il une limite de taille ?** Non. La seule limite est la place sur ton disque.

**Où sont mes fichiers convertis ?** Dans ton dossier *Téléchargements*, sous *Mutatio*, rangés par
type. Le panneau *Paramètres* affiche le chemin exact.

**Quelles langues sont disponibles ?** Français, anglais, espagnol, allemand et italien.

## Licence

[GPL-3.0](LICENSE) — créé par **Louis** ([@MortalHammer92](https://github.com/MortalHammer92)).
Mutatio inclut FFmpeg (GPL), Pandoc (GPL), Typst (Apache-2.0) et PyMuPDF (AGPL-3.0, utilisé pour la
conversion PDF vers Word) ; leurs licences sont livrées avec l'appli.
