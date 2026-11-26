"""Build the online version of Mutatio into docs/ (served by GitHub Pages).

    python scripts/build_website.py

The site is the app itself: the same interface (mutatio/web), the same Python engine (run in the
browser by Pyodide), plus website/online.js which replaces the desktop bridge. Run this script
after changing the interface, the engine or the formats; tests/test_website.py fails if docs/ is
out of date.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from mutatio import APP_NAME, VERSION, formats, i18n, web_bridge  # noqa: E402

SITE = "https://mortalhammer92.github.io/Mutatio/"
REPOSITORY = "https://github.com/MortalHammer92/Mutatio"
WEB = ROOT / "mutatio" / "web"
SOURCES = ROOT / "website"
# Engine files the browser needs (copied into docs/py/mutatio/)
PYTHON_FILES = ["__init__.py", "formats.py", "engine.py", "folders.py", "i18n.py", "tools.py", "web_bridge.py"]

DESCRIPTION = ("Free online file converter that runs in your browser: images, HEIC, audio, video, documents, "
               "PDF, spreadsheets, archives, subtitles and fonts. No upload, no ads, no account. "
               "Also available as a desktop app for Windows, macOS and Linux.")

HEAD = f"""<title>{APP_NAME} — free file converter, online and offline (no upload)</title>
<meta name="description" content="{DESCRIPTION}">
<link rel="canonical" href="{SITE}">
<link rel="icon" href="logo.png">
<meta name="theme-color" content="#111318">
<meta property="og:type" content="website">
<meta property="og:title" content="{APP_NAME} — convert any file, without uploading it">
<meta property="og:description" content="{DESCRIPTION}">
<meta property="og:url" content="{SITE}">
<meta property="og:image" content="{SITE}screenshot.png">
<meta name="twitter:card" content="summary_large_image">
<script type="application/ld+json">
{json.dumps({
    "@context": "https://schema.org",
    "@type": "SoftwareApplication",
    "name": APP_NAME,
    "description": DESCRIPTION,
    "url": SITE,
    "applicationCategory": "UtilitiesApplication",
    "operatingSystem": "Web browser, Windows 10, Windows 11, macOS, Linux",
    "softwareVersion": VERSION,
    "inLanguage": list(i18n.LANGUAGES),
    "offers": {"@type": "Offer", "price": "0", "priceCurrency": "EUR"},
    "license": "https://www.gnu.org/licenses/gpl-3.0.html",
    "downloadUrl": f"{REPOSITORY}/releases/latest",
    "screenshot": f"{SITE}screenshot.png",
    "featureList": ["HEIC to JPG", "PDF to Word", "MOV to MP4", "Video to GIF", "MP4 to MP3", "PNG to WebP",
                    "Word to PDF", "PDF to JPG", "CSV to Excel", "SVG to PNG", "FLAC to MP3", "TTF to WOFF2"],
    "author": {"@type": "Person", "name": "Louis", "url": "https://github.com/MortalHammer92"},
}, ensure_ascii=False, indent=1)}
</script>
<link rel="stylesheet" href="style.css">
<link rel="stylesheet" href="online.css">"""

BANNER = f"""<div class="online-banner" role="note">
  <span class="message"><svg viewBox="0 0 24 24" aria-hidden="true"><rect x="5" y="11" width="14" height="10" rx="2"/><path d="M8 11V8a4 4 0 0 1 8 0v3"/></svg>
  <span data-t="Online version: your files never leave your browser, but converting is slower than in the app.">Online version: your files never leave your browser, but converting is slower than in the app.</span></span>
  <a class="get" href="{REPOSITORY}/releases/latest" data-t="Download the app (free)">Download the app (free)</a>
  <a class="source" href="{REPOSITORY}" data-t="Source code">Source code</a>
  <span class="online-status" id="online-status" role="status" hidden></span>
</div>
<noscript><p style="padding:2rem">{DESCRIPTION} <a href="{REPOSITORY}">{REPOSITORY}</a></p></noscript>"""


def catalogue() -> dict:
    data = web_bridge.catalogue()
    data.update({
        "version": VERSION,
        "inputs": formats.INPUTS,
        "outputs": formats.OUTPUTS,
        "aliases": formats.ALIASES,
        "double_extensions": list(formats._DOUBLE_EXTENSIONS),
        "folders": {target: formats.storage_folder(target) for target in formats._OUTPUT_FAMILY},
        "app_only_inputs": list(web_bridge.APP_ONLY_INPUTS),
        "languages": i18n.LANGUAGES,
        "python_files": PYTHON_FILES,
    })
    return data


def page() -> str:
    html = (WEB / "index.html").read_text(encoding="utf-8")
    html = html.replace("<title>Mutatio</title>\n<link rel=\"stylesheet\" href=\"style.css\">", HEAD, 1)
    html = html.replace('<div class="app">', '<div class="app">\n' + BANNER, 1)
    # Online, "100% offline" would not be true: what stays true is that nothing is uploaded
    html = html.replace('<span data-t="100% offline">100% offline</span>', '<span data-t="No upload">No upload</span>', 1)
    html = html.replace('<script src="translations.js"></script>\n<script src="app.js"></script>',
                        '<script src="translations.js"></script>\n<script src="catalogue.js"></script>\n'
                        '<script src="online.js"></script>\n<script src="app.js"></script>', 1)
    for part in (HEAD, BANNER, "online.js"):
        if part not in html:
            raise SystemExit(f"mutatio/web/index.html changed: could not insert {part[:40]!r}")
    return html


def files() -> dict[str, bytes]:
    """Every generated file of the site, by path inside docs/."""
    result = {
        "index.html": page().encode("utf-8"),
        "catalogue.js": ("window.MUTATIO_CATALOGUE = " + json.dumps(catalogue(), ensure_ascii=False) + ";\n").encode("utf-8"),
        ".nojekyll": b"",  # without it, GitHub Pages would hide files starting with "_" (__init__.py)
    }
    for name in ("app.js", "style.css", "translations.js", "logo.png"):
        result[name] = (WEB / name).read_bytes()
    for name in ("online.js", "online.css", "ffmpeg-worker.js", "pandoc-worker.js"):
        result[name] = (SOURCES / name).read_bytes()
    for name in PYTHON_FILES:
        result[f"py/mutatio/{name}"] = (ROOT / "mutatio" / name).read_bytes()
    return result


def build(destination: Path = ROOT / "docs") -> None:
    for path, content in files().items():
        target = destination / path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(content)
    # docs/screenshot.png (README and preview image) is kept as it is


if __name__ == "__main__":
    build()
    print(f"Website ready in docs/ — {SITE}")
