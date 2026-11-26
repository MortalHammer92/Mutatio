<p align="center">
  <img src="assets/logo.png" width="128" alt="Mutatio logo">
</p>

<h1 align="center">Mutatio</h1>

<p align="center">
  <b>A free, offline file converter — images, audio, video, documents, PDF. No ads, no uploads, no account.</b><br>
  Windows · macOS · Linux — English · Français · Español · Deutsch · Italiano
</p>

<p align="center">
  <a href="https://github.com/MortalHammer92/Mutatio/actions/workflows/tests.yml"><img src="https://github.com/MortalHammer92/Mutatio/actions/workflows/tests.yml/badge.svg" alt="Tests"></a>
  <a href="https://github.com/MortalHammer92/Mutatio/releases/latest"><img src="https://img.shields.io/github/v/release/MortalHammer92/Mutatio" alt="Release"></a>
  <a href="LICENSE"><img src="https://img.shields.io/github/license/MortalHammer92/Mutatio" alt="License"></a>
</p>

<p align="center">
  <a href="https://mortalhammer92.github.io/Mutatio/"><b>Try it online</b></a> ·
  <a href="../../releases/latest">Download</a> ·
  <a href="#install">Install</a> ·
  <a href="#supported-formats">Formats</a> ·
  <a href="README.fr.md">Lire en français</a>
</p>

<p align="center">
  <a href="https://github.com/MortalHammer92/Mutatio/releases/latest/download/Mutatio-Setup-Windows.exe"><img src="https://img.shields.io/badge/Download-Windows-0078D6?style=for-the-badge&logo=windows&logoColor=white" alt="Download for Windows"></a>
  <a href="https://github.com/MortalHammer92/Mutatio/releases/latest/download/Mutatio-macOS-AppleSilicon.dmg"><img src="https://img.shields.io/badge/Download-macOS%20(Apple%20Silicon)-000000?style=for-the-badge&logo=apple&logoColor=white" alt="Download for macOS Apple Silicon"></a>
  <a href="https://github.com/MortalHammer92/Mutatio/releases/latest/download/Mutatio-macOS-Intel.dmg"><img src="https://img.shields.io/badge/Download-macOS%20(Intel)-555555?style=for-the-badge&logo=apple&logoColor=white" alt="Download for macOS Intel"></a>
  <a href="https://github.com/MortalHammer92/Mutatio/releases/latest/download/Mutatio-Linux.tar.gz"><img src="https://img.shields.io/badge/Download-Linux-FCC624?style=for-the-badge&logo=linux&logoColor=black" alt="Download for Linux"></a>
</p>

---

**Mutatio** is a free, open-source **offline file converter** for **Windows, macOS and Linux**.
Drop any file — a photo, a song, a video, a Word document, a PDF — pick the format you want,
and the result lands in a tidy folder. **Nothing is ever uploaded**: every conversion happens
on your computer.

**Try it without installing anything: [mortalhammer92.github.io/Mutatio](https://mortalhammer92.github.io/Mutatio/)**. The online version
is the same app running in your browser — your files never leave it, but converting is slower than
in the desktop app.

<p align="center"><img src="docs/screenshot.png" width="860" alt="Mutatio window: drop zone, conversion queue and format picker"></p>

## Why

Online converters are everywhere, and most of them come with the same problems: ads,
file size limits, sign-ups, and your private files uploaded to someone else's server.
Mutatio does the same job **without the internet**, in one simple window.

*Mutatio* is Latin for *change*.

- **100% offline.** Your files never leave your computer. No tracking, no telemetry.
- **No ads, no account, no limits.** Convert as many files as you like, as big as you like.
- **Universal.** 147 formats in one app, detected automatically.
- **Tidy by default.** Results are sorted into `Downloads/Mutatio/Images`, `Documents`,
  `Videos`, `Audio` and `Other`. Folders are recreated if you delete them, and existing files
  are never overwritten (`photo.webp`, `photo (2).webp`…).

## Features

- **Drag and drop** files or whole folders, or pick them with a button.
- **Mixed queue** — convert a photo, a video and a document in one go, each to its own format.
- **"All" button** — send every file in the queue to the same format in one click.
- **Quality slider** and **maximum width** for images and videos (great for email or the web).
- **Privacy** — removes GPS location and camera data (EXIF) from photos.
- **PDF tools** — documents to PDF, **PDF to editable Word** (text, tables and pictures rebuilt),
  PDF to images (one per page), SVG or text, and **several images combined into a single PDF**
  (perfect for scanned pages).
- **Video extras** — grab a still frame, extract the subtitles stored in a video, keep only the sound.
- **Spreadsheets and data** — CSV, Excel, LibreOffice Calc, JSON, XML, YAML and TOML, in every direction.
- **Open the folder automatically** when the conversion is done.
- **Dark and light themes**, **5 languages** detected automatically.
- **Real installer** — desktop shortcut, Start menu, and clean uninstall from Windows Settings.

## Supported formats

| Category | Reads | Writes |
|---|---|---|
| **Images** | PNG, JPG/JPEG, WebP, GIF (animated too), BMP, TIFF, ICO, AVIF, **HEIC/HEIF** (iPhone photos), **SVG**, **camera RAW** (DNG, CR2, CR3, NEF, ARW, ORF, RW2, RAF…), JPEG 2000, ICNS, TGA, QOI, PSD, DDS, PCX… | WebP, PNG, JPG, AVIF, HEIC, GIF, BMP, TIFF, ICO, ICNS, JPEG 2000, TGA, QOI, PDF |
| **Audio** | MP3, WAV, FLAC, OGG, Opus, M4A, AAC, WMA, AIFF, AC3, AMR, WavPack, APE, DSF, TTA, M4B… | MP3, M4A, AAC, FLAC, WAV, OGG, Opus, AIFF, WMA, AC3, WavPack, CAF (Apple Lossless), M4R (iPhone ringtone), MP2 |
| **Video** | MP4, MOV, MKV, AVI, WebM, WMV, FLV, MPG, 3GP, TS, M2TS, VOB, MXF, RMVB… | MP4, WebM, MKV, MOV, AVI, M4V, WMV, FLV, MPG, TS, 3GP, OGV, animated GIF/WebP, just the sound (MP3, M4A, AAC, OGG, Opus, WAV, FLAC), a still frame (JPG, PNG), the subtitles (SRT) |
| **Documents** | Markdown, TXT, HTML, DOCX, ODT, EPUB, RTF, LaTeX, RST, Org, Jupyter, FB2, OPML, Typst, DocBook, MediaWiki, Textile… | DOCX, **PDF**, ODT, HTML, MD, TXT, EPUB, RTF, **PowerPoint (PPTX)**, LaTeX, RST, AsciiDoc, Org, Typst, FB2, Jupyter, MediaWiki, DocBook |
| **PDF** | PDF | **DOCX (editable)**, ODT, RTF, HTML, MD, TXT, EPUB, PNG, JPG, WebP, TIFF, SVG (one image per page) |
| **Data** | CSV, TSV, JSON, JSON Lines, **Excel (XLSX)**, **LibreOffice Calc (ODS)**, XML, YAML, TOML | XLSX, ODS, CSV, TSV, JSON, JSON Lines, XML, YAML, TOML, HTML table, Markdown table |
| **Archives** | ZIP, **7Z**, TAR, TAR.GZ, TAR.BZ2, TAR.XZ, single GZ/BZ2/XZ files | ZIP, 7Z, TAR.GZ, TAR.XZ, TAR.BZ2, TAR |
| **Subtitles** | SRT, VTT, ASS, SSA, SUB, SMI, LRC | SRT, VTT, ASS, TTML, LRC, plain text |
| **Fonts** | TTF, OTF, WOFF, WOFF2 | WOFF2, WOFF, TTF, OTF |

Popular conversions: **HEIC to JPG**, **PDF to Word**, **MOV to MP4**, **video to GIF**, **MP4 to MP3**,
**PNG to WebP**, **Word to PDF**, **PDF to JPG**, **CSV to Excel**, **RAW to JPG**, **SVG to PNG**,
**FLAC to MP3**, **images to PDF**, **SRT to VTT**, **TTF to WOFF2**.

## Install

**Click the file for your computer** — it downloads directly, everything is included.
All versions: [latest release](../../releases/latest).

| System | File | How to install |
|---|---|---|
| **Windows** 10/11 (64-bit) | [**`Mutatio-Setup-Windows.exe`**](https://github.com/MortalHammer92/Mutatio/releases/latest/download/Mutatio-Setup-Windows.exe) | Double-click → **Install**. A *Mutatio* icon appears on the Desktop and in the Start menu. No admin rights needed. |
| **macOS** (Apple Silicon) | [**`Mutatio-macOS-AppleSilicon.dmg`**](https://github.com/MortalHammer92/Mutatio/releases/latest/download/Mutatio-macOS-AppleSilicon.dmg) | Open it, drag **Mutatio** into *Applications*. |
| **macOS** (Intel) | [**`Mutatio-macOS-Intel.dmg`**](https://github.com/MortalHammer92/Mutatio/releases/latest/download/Mutatio-macOS-Intel.dmg) | Same as above. |
| **Linux** (x86_64) | [**`Mutatio-Linux.tar.gz`**](https://github.com/MortalHammer92/Mutatio/releases/latest/download/Mutatio-Linux.tar.gz) | Extract, then run `./installer.sh` (no sudo). Mutatio appears in your applications menu and on the Desktop. |

**First launch warnings.** The app is free and not signed with a paid certificate, so the
system warns you the first time:

- **Windows** — *"Windows protected your PC"*: click **More info → Run anyway**.
- **macOS** — *"Mutatio cannot be opened"*: open **System Settings → Privacy & Security**,
  scroll down and click **Open Anyway** (only once).

The Windows installer is large (a few hundred MB) because every conversion engine is included,
so it may take a few seconds before its window appears.

**Uninstall** — Windows: *Settings → Apps → Mutatio → Uninstall* (you choose whether to keep
your converted files). macOS: drag the app to the Bin.
Linux: `~/.local/share/Mutatio/installer.sh --uninstall`.

## Run from source

Requires **Python 3.10+**.

```bash
git clone https://github.com/MortalHammer92/Mutatio.git
cd Mutatio
python -m pip install -r requirements-dev.txt
# conversion engines (FFmpeg, Pandoc, Typst) into ./tools
powershell -File scripts/download_tools.ps1    # Windows
bash scripts/download_tools.sh                 # macOS / Linux
python main.py
```

Run the tests: `python -m pytest` (real conversions on real files, 130+ tests).

The interface also opens in a plain browser (`mutatio/web/index.html`) with demo files.

### Online version

The site in `docs/` is the app itself: the same interface and the same Python engine, run in the
browser by [Pyodide](https://pyodide.org), with [ffmpeg.wasm](https://ffmpegwasm.netlify.app),
[pandoc.wasm](https://github.com/pandoc/pandoc-wasm), [typst.ts](https://github.com/Myriad-Dreamin/typst.ts),
[PDF.js](https://mozilla.github.io/pdf.js/), [MuPDF](https://mupdf.com) and [7z-wasm](https://github.com/use-strict/7z-wasm)
loaded on demand. Every conversion works online except camera RAW photos (desktop app only). Rebuild it after changing the app: `python scripts/build_website.py`
(a test fails if you forget).

### Build the installers

- **Automatically** — push a version tag; GitHub Actions tests on Windows, macOS and Linux,
  builds the four installers and publishes a release:
  ```bash
  git tag v1.0.0 && git push origin v1.0.0
  ```
- **Locally** — `scripts\build_windows.bat` on Windows, `bash scripts/build_unix.sh` on macOS/Linux.
  First publication on GitHub: `scripts\publish_github.bat`.

## How it works

Mutatio is a Python app with an HTML/CSS interface shown by [pywebview](https://pywebview.flowrl.com/).
It relies on proven open-source engines, all running locally:

| Engine | Used for |
|---|---|
| [Pillow](https://python-pillow.org) + [pillow-heif](https://github.com/bigcat88/pillow_heif) | images, HEIC photos, icons |
| [FFmpeg](https://ffmpeg.org) | audio, video, GIF, subtitles |
| [Pandoc](https://pandoc.org) + [Typst](https://typst.app) | documents, and documents to PDF |
| [rawpy](https://github.com/letmaik/rawpy) (LibRaw) | camera RAW photos |
| [pypdfium2](https://github.com/pypdfium2-team/pypdfium2) | reading and rendering PDF files |
| [pdf2docx](https://github.com/ArtifexSoftware/pdf2docx) + [PyMuPDF](https://pymupdf.readthedocs.io) | PDF to editable Word, PDF/SVG rendering |
| [openpyxl](https://openpyxl.readthedocs.io), [odfpy](https://github.com/eea/odfpy), [PyYAML](https://pyyaml.org) | Excel, LibreOffice Calc and YAML files |
| [py7zr](https://github.com/miurahr/py7zr) | 7z archives |
| [fontTools](https://github.com/fonttools/fonttools) + [Brotli](https://github.com/google/brotli) | fonts (TTF, OTF, WOFF, WOFF2) |
| Python standard library | CSV/JSON/XML/TOML, ZIP/TAR archives |

## Project structure

```
main.py                    opens the window, receives dropped files
mutatio/
  __init__.py              app name and version
  formats.py               what can be read, written, and where results go
  engine.py                the conversions themselves
  api.py                   bridge between the interface and the engine (background queue)
  folders.py               Downloads/Mutatio/… folders, recreated when needed
  tools.py                 finds and runs FFmpeg, Pandoc and Typst
  install.py               Windows install/uninstall (shortcuts, Settings › Apps)
  i18n.py                  translations of messages and folder names
  web/                     interface (HTML/CSS/JS, dark & light themes, translations.js)
  web_bridge.py            lets the online version run this same engine in the browser
installer/                 Windows installer window and Linux install script
website/                   online-only parts: browser engines (FFmpeg, Pandoc, Typst, PDF.js, MuPDF, 7-Zip), banner
docs/                      the online version, built by scripts/build_website.py (GitHub Pages)
tests/                     pytest suite: real conversions, API, translations, installer
scripts/                   engine downloads, builds, publishing
.github/workflows/         tests on 3 systems + release builds
```

The code is written in English; the interface is translated into 5 languages
(English, French, Spanish, German, Italian). `tests/test_translations.py` reports any sentence
missing a translation.

## FAQ

**Is Mutatio free?** Yes, free and open source (GPL-3.0), with no ads and no paid version.

**Does it upload my files?** No. Mutatio works fully offline: files are converted on your
computer and never sent anywhere.

**Can it convert iPhone photos (HEIC) to JPG?** Yes, and to WebP, PNG, AVIF or PDF.

**Can it convert Word to PDF without Microsoft Office?** Yes: DOCX, ODT, Markdown, HTML and
other documents can be converted to PDF. For Word, ODT and RTF files, if Microsoft Word or the free
[LibreOffice](https://www.libreoffice.org) is installed, Mutatio uses it so the PDF looks exactly like
the document (colours, fonts, page breaks); without them, the layout is simplified.

**Can it convert a PDF to an editable Word document?** Yes. Text, tables and pictures are rebuilt
into a DOCX you can edit (or ODT, RTF, HTML, Markdown, EPUB). Scanned PDFs are pictures of pages,
so their text cannot be extracted.

**Is there a file size limit?** No. The only limit is your disk space.

**Where are my converted files?** In your *Downloads* folder, under *Mutatio*, sorted by type.
The *Settings* panel shows the exact path.

**Which languages does the interface support?** English, French, Spanish, German and Italian.

## License

[GPL-3.0](LICENSE) — made by **Louis** ([@MortalHammer92](https://github.com/MortalHammer92)).
Mutatio bundles FFmpeg (GPL), Pandoc (GPL), Typst (Apache-2.0) and PyMuPDF (AGPL-3.0, used by the
PDF to Word conversion); their licences are shipped with the app.
