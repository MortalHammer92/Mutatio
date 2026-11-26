"""The engine: converts ONE file to ONE format and stores the result in the right place."""

from __future__ import annotations

import bz2
import csv
import datetime as _dt
import gzip
import html
import io
import json
import lzma
import re
import shutil
import sys
import tarfile
import tempfile
import xml.etree.ElementTree as ET
import zipfile
from dataclasses import dataclass
from pathlib import Path
from typing import Callable

from . import formats, tools
from .folders import free_path, output_folder
from .i18n import _

ProgressCallback = Callable[[float], None]
_PROGRESS_LINE = re.compile(r"^[a-z0-9_]+=\S*$")  # FFmpeg "-progress" lines: out_time_us=123…


class ConversionError(Exception):
    """Message meant for the user (translated)."""


@dataclass
class Options:
    quality: int = 82               # 40 to 100
    max_width: int | None = None  # images and videos: shrink if wider
    strip_metadata: bool = True       # GPS, camera, date...


def convert(source: str | Path, target: str, options: Options | None = None,
              base: Path | None = None, progress: ProgressCallback | None = None) -> Path:
    """Convert `source` to `cible` (e.g. "webp") and return the path of the created file (or folder)."""
    source = Path(source)
    options = options or Options()
    progress = progress or (lambda _p: None)
    if not source.is_file():
        raise ConversionError(_("The file is no longer at this location."))
    family = formats.input_family(source)
    if family is None:
        raise ConversionError(_(".{ext} files are not supported yet.", ext=formats.extension(source)))
    if target not in formats.OUTPUTS[family]:
        raise ConversionError(_("This file can't be converted to {format}.", format=formats.label(target)))

    folder = output_folder(formats.storage_folder(target), base)  # recreated if it was deleted
    try:
        if family == "pdf" and target in ("png", "jpg", "webp", "tiff", "svg"):
            return _pdf_to_pages(source, folder, target, options, progress)
    except ConversionError:
        raise
    except Exception as exc:
        raise ConversionError(_("Conversion failed: {error}", error=exc)) from exc

    output = free_path(folder, formats.stem(source), target)
    temporary = output.with_name(output.name + ".partial")  # never leave a half-written file behind
    try:
        if family == "image":
            _image(source, temporary, target, options)
        elif family in ("audio", "video"):
            _ffmpeg(source, temporary, target, family, options, progress)
        elif family == "subtitle":
            _subtitles(source, temporary, target, options, progress)
        elif family == "document":
            _pandoc(source, temporary, target)
        elif family == "pdf":
            _pdf_editable(source, temporary, target, progress)
        elif family == "data":
            _data(source, temporary, target)
        elif family == "archive":
            _archive(source, temporary, target)
        elif family == "font":
            _font(source, temporary, target)
        temporary.replace(output)
    except ConversionError:
        temporary.unlink(missing_ok=True)
        raise
    except Exception as exc:
        temporary.unlink(missing_ok=True)
        raise ConversionError(_("Conversion failed: {error}", error=exc)) from exc
    progress(1.0)
    return output


# Optional modules are imported by name (see _module), so PyInstaller cannot find them on its own:
# scripts/build.py bundles every module listed here, and a test checks that the list is complete.
OPTIONAL_MODULES = ("pillow_heif", "rawpy", "pypdfium2", "pymupdf", "pdf2docx", "yaml", "openpyxl", "odf",
                    "py7zr", "fontTools", "brotli")


def _module(name: str, what: str):
    """Import an optional module, or explain in plain words which feature is missing."""
    import importlib
    if name not in OPTIONAL_MODULES:
        raise ValueError(f"{name} must be listed in OPTIONAL_MODULES so that it is bundled")
    try:
        return importlib.import_module(name)
    except ImportError as exc:
        raise ConversionError(_("{what}: unavailable ({module} module missing).", what=what, module=name)) from exc


# ---------------------------------------------------------------- images (Pillow)

def _open_image(source: Path, options: Options | None = None):
    from PIL import Image
    ext = formats.extension(source)
    if ext in ("heic", "heif"):
        _module("pillow_heif", _("Reading HEIC photos")).register_heif_opener()
    elif ext == "svg":
        return _svg_to_image(source, options)
    elif ext in formats.RAW:
        return _raw_to_image(source)
    return Image.open(source)


def _svg_to_image(source: Path, options: Options | None):
    """SVG is a drawing, not pixels: PyMuPDF renders it, sharp, at about 2000 px wide."""
    from PIL import Image
    pymupdf = _module("pymupdf", _("Reading SVG images"))
    with pymupdf.open(str(source)) as doc:
        page = doc[0]
        width = page.rect.width or 1
        target = (options.max_width if options and options.max_width else None) or max(2000, width)
        zoom = min(target / width, 50)
        pix = page.get_pixmap(matrix=pymupdf.Matrix(zoom, zoom), alpha=True)
        return Image.frombytes("RGBA", (pix.width, pix.height), pix.samples)


def _raw_to_image(source: Path):
    """Camera RAW: developed like the camera would (white balance of the shot)."""
    from PIL import Image
    rawpy = _module("rawpy", _("Reading RAW photos"))
    with rawpy.imread(str(source)) as raw:
        pixels = raw.postprocess(use_camera_wb=True, output_bps=8)
    return Image.fromarray(pixels)


def _image(source: Path, output: Path, target: str, options: Options) -> None:
    from PIL import Image, ImageOps

    img = _open_image(source, options)
    exif = img.info.get("exif")
    animated = getattr(img, "is_animated", False) and target in ("gif", "webp")

    def prepare(image):
        image = ImageOps.exif_transpose(image)
        if options.max_width and image.width > options.max_width:
            height = round(image.height * options.max_width / image.width)
            image = image.resize((options.max_width, height), Image.LANCZOS)
        return image

    pillow_format = {"jpg": "JPEG", "tiff": "TIFF", "pdf": "PDF", "jp2": "JPEG2000", "heic": "HEIF"}.get(
        target, target.upper())
    params: dict = {}
    if target in ("jpg", "webp", "avif", "heic"):
        params["quality"] = options.quality
    if target in ("jpg", "png"):
        params["optimize"] = True
    if target == "jp2":  # compression ratio: 40 % quality ≈ 40:1, 100 % ≈ 5:1
        params.update(quality_mode="rates", quality_layers=[round(_scale(options.quality, 40, 5), 1)],
                      irreversible=True)
    if target == "heic":
        _module("pillow_heif", _("Writing HEIC photos")).register_heif_opener()
    if exif and not options.strip_metadata and target in ("jpg", "webp", "png", "tiff", "avif", "heic"):
        params["exif"] = exif

    if animated:
        images = []
        for i in range(img.n_frames):
            img.seek(i)
            images.append(prepare(img.convert("RGBA")))
        images[0].save(output, format=pillow_format, save_all=True, append_images=images[1:],
                       loop=img.info.get("loop", 0), duration=img.info.get("duration", 100), **params)
        return

    img = prepare(img)
    if target in ("jpg", "bmp", "pdf", "jp2"):  # no transparency: white background
        img = _aplatir(img)
    elif target == "gif":
        img = img.convert("RGBA") if img.mode in ("RGBA", "LA", "P") else img.convert("RGB")
    elif img.mode not in ("RGB", "RGBA", "L", "LA"):
        img = img.convert("RGBA" if "A" in img.getbands() or img.mode == "P" else "RGB")
    if target in ("heic", "qoi", "tga") and img.mode in ("L", "LA"):
        img = img.convert("RGBA" if img.mode == "LA" else "RGB")
    if target == "ico":
        side = min(256, max(img.size))
        params["sizes"] = [(s, s) for s in (16, 24, 32, 48, 64, 128, 256) if s <= side]
    if target == "icns":  # macOS icons are square: centre the picture on a transparent square
        img = _square(img.convert("RGBA"), 1024)
    img.save(output, format=pillow_format, **params)


def _square(img, max_side: int):
    from PIL import Image
    img.thumbnail((max_side, max_side), Image.LANCZOS)
    side = max(img.size)
    background = Image.new("RGBA", (side, side), (0, 0, 0, 0))
    background.paste(img, ((side - img.width) // 2, (side - img.height) // 2))
    return background


def _aplatir(img):
    from PIL import Image
    if img.mode in ("RGBA", "LA", "P"):
        img = img.convert("RGBA")
        background = Image.new("RGB", img.size, (255, 255, 255))
        background.paste(img, mask=img.getchannel("A"))
        return background
    return img.convert("RGB")


# ---------------------------------------------------------------- audio / video (FFmpeg)

def _scale(quality: int, worst: float, best: float) -> float:
    """Map the interface quality (40..100) to an engine setting."""
    t = (max(40, min(100, quality)) - 40) / 60
    return worst + (best - worst) * t


# Container FFmpeg must write (the temporary file ends in ".partial", so it cannot guess)
_CONTAINER = {"m4a": "ipod", "m4r": "ipod", "m4v": "mp4", "mkv": "matroska", "aac": "adts", "wma": "asf",
              "wmv": "asf", "mpg": "mpeg", "ts": "mpegts", "ogv": "ogg", "vtt": "webvtt",
              "jpg": "image2", "png": "image2", "webp": "webp"}


def _arguments_audio(target: str, options: Options) -> list[str] | None:
    q = options.quality
    bitrate = f"{round(_scale(q, 96, 320) / 32) * 32}k"
    audio = {
        "mp3": ["-c:a", "libmp3lame", "-q:a", str(round(_scale(q, 7, 0)))],
        "m4a": ["-c:a", "aac", "-b:a", bitrate],
        "aac": ["-c:a", "aac", "-b:a", bitrate],
        "m4r": ["-c:a", "aac", "-b:a", bitrate, "-t", "40"],  # iPhone ringtones stop at 40 seconds
        "ogg": ["-c:a", "libvorbis", "-q:a", str(round(_scale(q, 3, 9)))],
        "opus": ["-c:a", "libopus", "-b:a", f"{round(_scale(q, 64, 192))}k"],
        "wma": ["-c:a", "wmav2", "-b:a", f"{min(256, round(_scale(q, 96, 256) / 32) * 32)}k"],
        "ac3": ["-c:a", "ac3", "-b:a", f"{round(_scale(q, 192, 448) / 32) * 32}k"],
        "mp2": ["-c:a", "mp2", "-b:a", f"{round(_scale(q, 160, 384) / 32) * 32}k"],
        "flac": ["-c:a", "flac"],
        "wv": ["-c:a", "wavpack"],
        "caf": ["-c:a", "alac"],  # Apple Lossless
        "wav": ["-c:a", "pcm_s16le"],
        "aiff": ["-c:a", "pcm_s16be"],
    }
    if target not in audio:
        return None
    return ["-vn", "-sn", *audio[target]] + (["-map_metadata", "-1"] if options.strip_metadata else [])


def _arguments_video(target: str, options: Options) -> list[str]:
    q = options.quality
    scale = ["-vf", f"scale='min({options.max_width},iw)':-2"] if options.max_width else []
    meta = ["-map_metadata", "-1"] if options.strip_metadata else []
    crf_x264 = str(round(_scale(q, 32, 18)))
    x264 = ["-c:v", "libx264", "-preset", "veryfast", "-crf", crf_x264, "-pix_fmt", "yuv420p"]
    if target in ("gif", "webp"):  # short looping animation, no sound
        width = min(options.max_width or 480, 640)
        if target == "gif":
            filter_graph = (f"fps=12,scale='min({width},iw)':-1:flags=lanczos,split[a][b];"
                      "[a]palettegen[p];[b][p]paletteuse")
            return ["-vf", filter_graph, "-loop", "0", "-an", "-sn"]
        return ["-vf", f"fps=15,scale='min({width},iw)':-1:flags=lanczos", "-c:v", "libwebp_anim",
                "-quality", str(round(_scale(q, 50, 90))), "-loop", "0", "-an", "-sn"]
    if target in ("mp4", "mov", "mkv", "m4v", "flv", "ts"):
        args = x264 + ["-c:a", "aac", "-b:a", "160k", "-sn"]
        if target in ("mp4", "mov", "m4v"):
            args += ["-movflags", "+faststart"]
        return args + scale + meta
    if target == "3gp":  # old phones: small picture, mono-friendly sound
        width = min(options.max_width or 640, 640)
        return ["-c:v", "libx264", "-profile:v", "baseline", "-preset", "veryfast", "-crf", crf_x264,
                "-pix_fmt", "yuv420p", "-vf", f"scale='min({width},iw)':-2",
                "-c:a", "aac", "-b:a", "96k", "-sn"] + meta
    if target == "webm":
        return ["-c:v", "libvpx-vp9", "-crf", str(round(_scale(q, 42, 24))), "-b:v", "0",
                "-deadline", "good", "-cpu-used", "5", "-row-mt", "1",
                "-c:a", "libopus", "-b:a", "128k", "-sn"] + scale + meta
    if target == "ogv":
        return ["-c:v", "libtheora", "-q:v", str(round(_scale(q, 4, 10))),
                "-c:a", "libvorbis", "-q:a", "5", "-sn"] + scale + meta
    if target == "avi":
        return ["-c:v", "mpeg4", "-q:v", str(round(_scale(q, 10, 2))),
                "-c:a", "libmp3lame", "-q:a", "2", "-sn"] + scale + meta
    if target == "wmv":
        return ["-c:v", "wmv2", "-q:v", str(round(_scale(q, 10, 2))),
                "-c:a", "wmav2", "-b:a", "192k", "-sn"] + scale + meta
    if target == "mpg":  # DVD-style MPEG-2
        return ["-c:v", "mpeg2video", "-q:v", str(round(_scale(q, 10, 2))), "-pix_fmt", "yuv420p",
                "-c:a", "mp2", "-b:a", "224k", "-sn"] + scale + meta
    raise ConversionError(_("Unknown output format {format}.", format=formats.label(target)))


def _probe(source: Path) -> tuple[float | None, int]:
    """Duration in seconds and number of subtitle tracks (ffprobe)."""
    ffprobe = tools.find("ffprobe")
    if not ffprobe:
        return None, 0
    result = tools.run([ffprobe, "-v", "error", "-show_entries", "format=duration:stream=codec_type",
                              "-of", "json", str(source)])
    try:
        info = json.loads(result.stdout or "{}")
    except ValueError:
        return None, 0
    try:
        duration = float(info.get("format", {}).get("duration"))
    except (TypeError, ValueError):
        duration = None
    subtitles = sum(1 for s in info.get("streams", []) if s.get("codec_type") == "subtitle")
    return duration, subtitles


def ffmpeg_plan(source: str, target: str, options: Options, duration: float | None = None,
                subtitles: int | None = None) -> tuple[list[str], list[str], float | None]:
    """FFmpeg options for one audio/video conversion: (before "-i", after "-i", duration for the progress bar).

    Shared by the app and the online version (which runs FFmpeg compiled for the browser).
    `subtitles` is the number of subtitle tracks, or None when it is not known.
    """
    before: list[str] = []  # options placed before "-i" (fast seeking)
    args = _arguments_audio(target, options)
    if args is None and target in ("jpg", "png"):  # one still frame, from the middle of the video
        if duration:
            before = ["-ss", f"{duration / 2:.3f}"]
        args = ["-frames:v", "1", "-an", "-sn", "-update", "1"]
        if options.max_width:
            args += ["-vf", f"scale='min({options.max_width},iw)':-2"]
        args += (["-c:v", "mjpeg", "-q:v", str(round(_scale(options.quality, 8, 2)))] if target == "jpg"
                 else ["-c:v", "png"])
        duration = None
    elif args is None and target == "srt":  # subtitles stored inside the video
        if subtitles == 0:
            raise ConversionError(_("This video has no subtitles."))
        args = ["-map", "0:s:0", "-c:s", "srt"]
        duration = None
    elif args is None:
        args = _arguments_video(target, options)
    return before, args, duration


def _ffmpeg(source: Path, output: Path, target: str, family: str, options: Options,
            progress: ProgressCallback) -> None:
    duration, subtitles = _probe(source)
    before, args, duration = ffmpeg_plan(str(source), target, options, duration, subtitles)
    _run_ffmpeg([*before, "-i", str(source), *args], output, target, duration, progress)


def _run_ffmpeg(entry: list[str], output: Path, target: str, duration: float | None,
                   progress: ProgressCallback) -> None:
    ffmpeg = tools.find("ffmpeg")
    if not ffmpeg:
        raise ConversionError(_("Audio/video engine (FFmpeg) not found."))
    command = [ffmpeg, "-hide_banner", "-nostdin", "-loglevel", "error", "-y", *entry,
                "-progress", "pipe:1", "-nostats", "-f", _CONTAINER.get(target, target), str(output)]
    process = tools.popen(command)
    errors = []
    for row in process.stdout:
        row = row.strip()
        if _PROGRESS_LINE.match(row):
            if duration and row.startswith("out_time_us="):
                try:
                    progress(min(0.99, int(row.split("=")[1]) / 1_000_000 / duration))
                except ValueError:
                    pass
        elif row:
            errors.append(row)
    if process.wait() != 0:
        text = " ".join(errors)
        if "bitmap to bitmap" in text or "text to text" in text:
            raise ConversionError(_("These subtitles are pictures: no text can be extracted."))
        last = errors[-1] if errors else "erreur inconnue"
        raise ConversionError(_("FFmpeg couldn't convert this file ({detail}).", detail=last[:160]))


# ---------------------------------------------------------------- subtitles

# Subtitle outputs that need a specific FFmpeg encoder
SUBTITLE_CODECS = {"ttml": ["-c:s", "ttml"], "lrc": ["-c:s", "text"]}


def srt_to_text(srt: str) -> str:
    """Keep only the spoken lines of an SRT file (no numbers, timings, styles or repeats)."""
    rows, previous = [], None
    for row in srt.splitlines():
        row = re.sub(r"<[^>]+>|\{[^}]*\}", "", row).strip()  # drop <i>, {\an8}...
        if not row or row.isdigit() or "-->" in row or row == previous:
            continue
        rows.append(row)
        previous = row
    return "\n".join(rows) + "\n"


def _subtitles(source: Path, output: Path, target: str, options: Options, progress: ProgressCallback) -> None:
    if target != "txt":
        _run_ffmpeg(["-i", str(source), *SUBTITLE_CODECS.get(target, [])], output, target, None, progress)
        return
    # Plain text: convert to SRT first, then keep only the spoken lines
    with tempfile.TemporaryDirectory() as folder:
        srt = Path(folder) / "text.srt"
        _run_ffmpeg(["-i", str(source)], srt, "srt", None, progress)
        output.write_text(srt_to_text(srt.read_text(encoding="utf-8", errors="replace")), encoding="utf-8")


# ---------------------------------------------------------------- documents (Pandoc)

_READERS = {"txt": "markdown", "md": "markdown", "markdown": "markdown", "htm": "html", "xhtml": "html",
             "tex": "latex", "latex": "latex", "typ": "typst", "dbk": "docbook", "wiki": "mediawiki",
             "mediawiki": "mediawiki"}
_WRITERS = {"txt": "plain", "md": "gfm", "tex": "latex", "adoc": "asciidoc", "typ": "typst",
              "wiki": "mediawiki", "dbk": "docbook5"}


def pandoc_options(source: str, target: str, title: str | None = None) -> dict:
    """Pandoc settings for one document conversion, shared by the app and the online version."""
    ext = formats.extension(source)
    options = {"from": _READERS.get(ext, ext), "to": _WRITERS.get(target, target),
               "standalone": target in ("html", "tex", "rtf", "epub", "typ", "dbk", "fb2"),
               "embed-resources": target == "html", "metadata": {}}
    if target in ("html", "epub", "fb2", "dbk"):
        options["metadata"]["pagetitle"] = title or formats.stem(source)
    return options


def _pandoc(source: Path, output: Path, target: str, title: str | None = None) -> None:
    pandoc = tools.find("pandoc")
    if not pandoc:
        raise ConversionError(_("Document engine (Pandoc) not found."))
    if target == "pdf":
        ext = formats.extension(source)
        _pandoc_pdf(pandoc, source, output, _READERS.get(ext, ext))
        return
    settings = pandoc_options(str(source), target, title)
    command = [pandoc, str(source), "-f", settings["from"], "-t", settings["to"], "-o", str(output)]
    if settings["standalone"]:
        command.append("--standalone")
    for key, value in settings["metadata"].items():
        command += ["--metadata", f"{key}={value}"]
    if settings["embed-resources"]:
        command.append("--embed-resources")
    result = tools.run(command, cwd=str(source.parent))
    if result.returncode != 0:
        raise ConversionError(_("Pandoc couldn't convert this document ({detail}).", detail=result.stderr.strip()[:160]))


# Documents an office suite can print exactly as they look (fonts, colours, tables, page breaks)
OFFICE_INPUTS = ("docx", "odt", "rtf")

# Word's PowerShell automation: open read-only, export as PDF (17 = wdExportFormatPDF), close without saving
_WORD_SCRIPT = """$ErrorActionPreference = 'Stop'
$word = New-Object -ComObject Word.Application
try {
  $word.Visible = $false
  $word.DisplayAlerts = 0
  $document = $word.Documents.Open($args[0], $false, $true, $false)
  try { $document.ExportAsFixedFormat($args[1], 17) } finally { $document.Close(0) }
} finally { $word.Quit() }
"""


def _office_pdf(source: Path, output: Path) -> bool:
    """Word/ODT/RTF -> PDF with LibreOffice or Microsoft Word, if installed. False if neither could do it."""
    with tempfile.TemporaryDirectory() as folder:
        folder = Path(folder)
        copy = folder / f"document.{formats.extension(source)}"  # simple name: no quoting problems
        shutil.copy2(source, copy)
        pdf = folder / "document.pdf"
        soffice = tools.find_libreoffice()
        if soffice:
            profile = (folder / "profile").resolve().as_uri()  # own profile: works even if LibreOffice is open
            try:
                tools.run([soffice, f"-env:UserInstallation={profile}", "--headless", "--norestore",
                           "--convert-to", "pdf", "--outdir", str(folder), str(copy)], timeout=300)
            except Exception:
                pass
        if not pdf.exists() and tools.has_microsoft_word():
            script = folder / "export.ps1"
            script.write_text(_WORD_SCRIPT, encoding="utf-8-sig")
            try:
                tools.run(["powershell", "-NoProfile", "-NonInteractive", "-ExecutionPolicy", "Bypass",
                           "-File", str(script), str(copy.resolve()), str(pdf.resolve())], timeout=300)
            except Exception:
                pass
        if pdf.exists() and pdf.stat().st_size > 0:
            shutil.move(str(pdf), output)
            return True
    return False


def _typst_header(fonts: tuple[str, ...] | None = None) -> str:
    """Typst settings added to Pandoc's layout: readable tables, a plain font, nothing centred."""
    if fonts is None:
        first = {"win32": "Segoe UI", "darwin": "Helvetica Neue"}.get(sys.platform, "DejaVu Sans")
        fonts = (first, "Arial", "Liberation Sans", "DejaVu Sans")
    font_list = ", ".join(f'"{f}"' for f in fonts)
    return f"""#set text(font: ({font_list}), size: 10.5pt)
#set par(justify: false)
// Pandoc puts each table in a figure, which Typst may not split: a table longer than a page
// would then overflow and its last rows be printed on top of each other.
#show figure: set block(breakable: true)
#show table: set align(left + top)
#set table(stroke: 0.5pt + luma(170), inset: 5pt, fill: (x, y) => if y == 0 {{ luma(232) }})
"""


def _pandoc_pdf(pandoc: str, source: Path, output: Path, reader: str) -> None:
    """Document -> PDF. Office documents are printed by Word or LibreOffice when one is installed;
    otherwise Pandoc lays the document out and Typst builds the PDF (no LaTeX needed)."""
    if formats.extension(source) in OFFICE_INPUTS and _office_pdf(source, output):
        return
    typst = tools.find("typst")
    if not typst:
        raise ConversionError(_("PDF engine (Typst) not found."))
    with tempfile.TemporaryDirectory() as folder:
        pdf = Path(folder) / "document.pdf"
        header = Path(folder) / "header.typ"
        header.write_text(_typst_header(), encoding="utf-8")
        result = tools.run([pandoc, str(source), "-f", reader, "-o", str(pdf),
                            f"--pdf-engine={typst}", f"--extract-media={folder}", f"--include-in-header={header}",
                            "--metadata", f"title-meta={formats.stem(source)}"],
                           cwd=str(source.parent))
        if result.returncode != 0 or not pdf.exists():
            raise ConversionError(_("Pandoc couldn't convert this document ({detail}).",
                                     detail=result.stderr.strip()[:160]))
        shutil.move(str(pdf), output)


# ---------------------------------------------------------------- PDF

def _open_pdf(source: Path):
    pdfium = _module("pypdfium2", _("Reading PDFs"))
    try:
        return pdfium.PdfDocument(str(source))
    except Exception as exc:
        raise ConversionError(_("This PDF is damaged or password-protected.")) from exc


def _pdf_to_text(source: Path, output: Path) -> None:
    pdf = _open_pdf(source)
    try:
        pages = []
        for page in pdf:
            text = page.get_textpage().get_text_range()
            pages.append(text.replace("\r\n", "\n").strip())
        output.write_text("\n\n\f".join(pages) + "\n", encoding="utf-8")
    finally:
        pdf.close()


def _pdf_to_docx(source: Path, output: Path) -> None:
    """Rebuild an editable Word document: paragraphs, tables, pictures and layout (pdf2docx)."""
    pdf2docx = _module("pdf2docx", _("PDF to Word conversion"))
    _open_pdf(source).close()  # clear message for damaged or locked PDFs
    converter = pdf2docx.Converter(str(source))
    try:
        converter.convert(str(output))
    finally:
        converter.close()
    if not output.exists() or output.stat().st_size == 0:
        raise ConversionError(_("This PDF can't be rebuilt as an editable document."))


def _pdf_editable(source: Path, output: Path, target: str, progress: ProgressCallback) -> None:
    if target == "txt":
        _pdf_to_text(source, output)
    elif target == "docx":
        _pdf_to_docx(source, output)
    else:  # PDF -> Word (keeps tables and pictures) -> any other document format
        with tempfile.TemporaryDirectory() as folder:
            docx = Path(folder) / f"{formats.stem(source)}.docx"
            _pdf_to_docx(source, docx)
            progress(0.7)
            _pandoc(docx, output, target)


def _pdf_to_pages(source: Path, folder: Path, target: str, options: Options,
                  progress: ProgressCallback) -> Path:
    """One file per page. A single page gives one file; several pages give a "name (PDF)" folder."""
    name = formats.stem(source)
    if target == "svg":
        pymupdf = _module("pymupdf", _("PDF to SVG conversion"))
        _open_pdf(source).close()
        doc = pymupdf.open(str(source))
        count = len(doc)

        def write(i: int, path: Path) -> None:
            path.write_text(doc[i].get_svg_image(text_as_path=False), encoding="utf-8")
    else:
        doc = _open_pdf(source)
        count = len(doc)

        def write(i: int, path: Path) -> None:
            _page_to_image(doc[i], path, target, options)
    try:
        if count == 0:
            raise ConversionError(_("This PDF has no pages."))
        if count == 1:
            output = free_path(folder, name, target)
            temporary = output.with_name(output.name + ".partial")
            try:
                write(0, temporary)
                temporary.replace(output)
            finally:
                temporary.unlink(missing_ok=True)
            progress(1.0)
            return output
        final = folder / f"{name} (PDF)"
        n = 2
        while final.exists():
            final = folder / f"{name} (PDF) ({n})"
            n += 1
        temporary = final.with_name(final.name + ".partial")
        shutil.rmtree(temporary, ignore_errors=True)
        temporary.mkdir()
        try:
            digits = len(str(count))
            for i in range(count):
                write(i, temporary / f"{name} - {str(i + 1).zfill(digits)}.{target}")
                progress((i + 1) / count)
            temporary.rename(final)
        except Exception:
            shutil.rmtree(temporary, ignore_errors=True)
            raise
        return final
    finally:
        doc.close()


def _page_to_image(page, output: Path, target: str, options: Options) -> None:
    width_pt = page.get_width()
    scale = 150 / 72  # 150 dots per inch: sharp on screen and in print
    if options.max_width and width_pt * scale > options.max_width:
        scale = options.max_width / width_pt
    image = page.render(scale=scale).to_pil().convert("RGB")
    if target in ("jpg", "webp"):
        params = {"quality": options.quality}
    elif target == "tiff":
        params = {"compression": "tiff_lzw"}
    else:
        params = {"optimize": True}
    image.save(output, format={"jpg": "JPEG"}.get(target, target.upper()), **params)


# ---------------------------------------------------------------- data (tables)

def _read_table(source: Path) -> list[dict]:
    """Every data format is read as a list of rows: [{"column": value, ...}, ...]."""
    ext = formats.ALIASES.get(formats.extension(source), formats.extension(source))
    if ext == "xlsx":
        return _read_xlsx(source)
    if ext == "ods":
        return _read_ods(source)
    text = source.read_text(encoding="utf-8-sig")
    if ext == "json":
        return _to_rows(json.loads(text), "JSON")
    if ext == "jsonl":
        return _to_rows([json.loads(l) for l in text.splitlines() if l.strip()], "JSON Lines")
    if ext == "yaml":
        yaml = _module("yaml", _("Reading YAML"))
        return _to_rows(yaml.safe_load(text), "YAML")
    if ext == "toml":
        import tomllib
        return _to_rows(tomllib.loads(text), "TOML")
    if ext == "xml":
        return _read_xml(text)
    separator = "\t" if ext == "tsv" else None
    if separator is None:
        try:
            separator = csv.Sniffer().sniff(text[:4096], delimiters=",;\t|").delimiter
        except csv.Error:
            separator = ","
    return list(csv.DictReader(io.StringIO(text), delimiter=separator))


def _to_rows(data, name: str) -> list[dict]:
    """Accept a list of objects, a single object, or an object holding one list of objects."""
    if isinstance(data, dict):
        lists = [v for v in data.values() if isinstance(v, list) and v and all(isinstance(x, dict) for x in v)]
        data = lists[0] if len(lists) == 1 else [data]
    if not isinstance(data, list) or not all(isinstance(l, dict) for l in data):
        raise ConversionError(_("This {format} file is not a list of records: it can't be turned into a table.",
                                 format=name))
    return data


def _read_xml(text: str) -> list[dict]:
    root = ET.fromstring(text)
    rows = []
    for element in root:
        row = dict(element.attrib)
        for child in element:
            name = child.get("name") if child.tag == "field" and child.get("name") else child.tag
            row[name] = (child.text or "").strip()
        if not len(element) and not element.attrib:
            row[element.tag] = (element.text or "").strip()
        rows.append(row)
    return rows


def _read_xlsx(source: Path) -> list[dict]:
    openpyxl = _module("openpyxl", _("Reading Excel files"))
    workbook = openpyxl.load_workbook(source, read_only=True, data_only=True)
    try:
        rows = list(workbook.worksheets[0].iter_rows(values_only=True))
    finally:
        workbook.close()
    return _from_grid(rows)


def _read_ods(source: Path) -> list[dict]:
    _module("odf", _("Reading LibreOffice Calc files"))
    from odf.opendocument import load
    from odf.table import Table, TableCell, TableRow
    from odf.text import P
    sheets = load(str(source)).spreadsheet.getElementsByType(Table)
    grid = []
    for row in sheets[0].getElementsByType(TableRow) if sheets else []:
        values = []
        for cell in row.getElementsByType(TableCell):
            repeats = int(cell.getAttribute("numbercolumnsrepeated") or 1)
            text = "\n".join(str(p) for p in cell.getElementsByType(P))
            values += [text] * min(repeats, 1000)
        repeats = int(row.getAttribute("numberrowsrepeated") or 1)
        grid += [values] * min(repeats, 1000)
    return _from_grid(grid)


def _from_grid(grid: list) -> list[dict]:
    """First row = column names. Empty trailing rows and columns are dropped."""
    grid = [list(l) for l in grid if any(v not in (None, "") for v in l)]
    if not grid:
        return []
    header = [str(v) if v not in (None, "") else f"colonne {i + 1}" for i, v in enumerate(grid[0])]
    while header and header[-1].startswith("colonne ") and all(
            len(l) < len(header) or l[len(header) - 1] in (None, "") for l in grid[1:]):
        header.pop()
    return [{c: (l[i] if i < len(l) else None) for i, c in enumerate(header)} for l in grid[1:]]


def _columns(rows: list[dict]) -> list[str]:
    columns: list[str] = []
    for row in rows:
        for key in row:
            if key not in columns:
                columns.append(key)
    return columns


def _text(value) -> str:
    if isinstance(value, (dict, list)):
        return json.dumps(value, ensure_ascii=False, default=str)
    if isinstance(value, (_dt.date, _dt.time)):
        return value.isoformat()
    return "" if value is None else str(value)


# "1,234" stays text (thousands or decimals? can't tell); "7,5" and "1.234" become numbers
_NUMBER = re.compile(r"-?(0|[1-9]\d*)(\.\d+|,\d{1,2}|,\d{4,})?")


def _value_spreadsheet(value):
    """Text that looks like a number becomes a number in Excel (but "01234" stays text)."""
    if isinstance(value, str) and _NUMBER.fullmatch(value.strip()):
        count = value.strip().replace(",", ".")
        return float(count) if "." in count else int(count)
    if isinstance(value, (dict, list)):
        return _text(value)
    return value


def _data(source: Path, output: Path, target: str) -> None:
    rows = _read_table(source)
    columns = _columns(rows)
    if target == "json":
        output.write_text(json.dumps(rows, ensure_ascii=False, indent=2, default=_text), encoding="utf-8")
    elif target == "jsonl":
        output.write_text("".join(json.dumps(l, ensure_ascii=False, default=_text) + "\n" for l in rows),
                          encoding="utf-8")
    elif target in ("csv", "tsv"):
        with output.open("w", encoding="utf-8-sig", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=columns, delimiter="\t" if target == "tsv" else ",")
            writer.writeheader()
            for row in rows:
                writer.writerow({c: _text(row.get(c, "")) for c in columns})
    elif target == "xlsx":
        _write_xlsx(rows, columns, output)
    elif target == "ods":
        _write_ods(rows, columns, output)
    elif target == "xml":
        _write_xml(rows, output)
    elif target == "yaml":
        yaml = _module("yaml", _("Writing YAML"))
        clean = json.loads(json.dumps(rows, default=_text))  # dates -> text, plain types only
        output.write_text(yaml.safe_dump(clean, allow_unicode=True, sort_keys=False), encoding="utf-8")
    elif target == "toml":
        output.write_text(_toml(rows), encoding="utf-8")
    elif target == "html":
        head = "".join(f"<th>{html.escape(c)}</th>" for c in columns)
        body = "".join("<tr>" + "".join(f"<td>{html.escape(_text(l.get(c)))}</td>" for c in columns) + "</tr>\n"
                        for l in rows)
        title = html.escape(formats.stem(source))
        output.write_text(
            f"<!doctype html>\n<html><head><meta charset=\"utf-8\"><title>{title}</title>\n<style>"
            "body{font-family:system-ui,sans-serif;margin:2rem}table{border-collapse:collapse}"
            "th,td{border:1px solid #ccc;padding:.35rem .6rem;text-align:left}th{background:#f1f0ff}"
            "tr:nth-child(even) td{background:#fafafa}</style></head>\n<body>\n"
            f"<table>\n<thead><tr>{head}</tr></thead>\n<tbody>\n{body}</tbody>\n</table>\n</body></html>\n",
            encoding="utf-8")
    elif target == "md":
        def cell(v) -> str:
            return _text(v).replace("|", "\\|").replace("\n", "<br>")
        text = ["| " + " | ".join(cell(c) for c in columns) + " |",
                 "|" + "|".join(" --- " for _c in columns) + "|"]
        text += ["| " + " | ".join(cell(l.get(c)) for c in columns) + " |" for l in rows]
        output.write_text("\n".join(text) + "\n", encoding="utf-8")


def _write_xlsx(rows: list[dict], columns: list[str], output: Path) -> None:
    openpyxl = _module("openpyxl", _("Writing Excel files"))
    from openpyxl.styles import Font
    workbook = openpyxl.Workbook()
    sheet = workbook.active
    sheet.append(columns)
    for cell in sheet[1]:
        cell.font = Font(bold=True)
    for row in rows:
        sheet.append([_value_spreadsheet(row.get(c)) for c in columns])
    sheet.freeze_panes = "A2"
    for i, column in enumerate(columns, start=1):
        width = max([len(column)] + [len(_text(l.get(column))) for l in rows[:500]])
        sheet.column_dimensions[openpyxl.utils.get_column_letter(i)].width = min(60, width + 2)
    workbook.save(output)


def _write_ods(rows: list[dict], columns: list[str], output: Path) -> None:
    _module("odf", _("Writing LibreOffice Calc files"))
    from odf.opendocument import OpenDocumentSpreadsheet
    from odf.table import Table, TableCell, TableRow
    from odf.text import P
    document = OpenDocumentSpreadsheet()
    table = Table(name="Mutatio")

    def make_row(values) -> TableRow:
        r = TableRow()
        for v in values:
            v = _value_spreadsheet(v)
            if isinstance(v, bool) or not isinstance(v, (int, float)):
                c = TableCell(valuetype="string")
                c.addElement(P(text=_text(v)))
            else:
                c = TableCell(valuetype="float", value=v)
                c.addElement(P(text=str(v)))
            r.addElement(c)
        return r

    table.addElement(make_row(columns))
    for row in rows:
        table.addElement(make_row([row.get(c) for c in columns]))
    document.spreadsheet.addElement(table)
    with output.open("wb") as f:  # odfpy adds ".ods" to names it does not recognise: write to a stream
        document.write(f)


def _write_xml(rows: list[dict], output: Path) -> None:
    root = ET.Element("rows")
    for row in rows:
        element = ET.SubElement(root, "row")
        for key, value in row.items():
            key = str(key)
            if re.fullmatch(r"[A-Za-z_][\w.-]*", key) and not key.lower().startswith("xml"):
                field = ET.SubElement(element, key)
            else:  # "code postal" is not a valid tag name: <field name="code postal">
                field = ET.SubElement(element, "field", name=key)
            field.text = _text(value)
    ET.indent(root)
    output.write_bytes(ET.tostring(root, encoding="utf-8", xml_declaration=True) + b"\n")


def _toml(rows: list[dict]) -> str:
    """Minimal TOML writer: one [[rows]] table per row (TOML has no "empty" value: those are skipped)."""
    def key(c) -> str:
        c = str(c)
        return c if re.fullmatch(r"[A-Za-z0-9_-]+", c) else json.dumps(c, ensure_ascii=False)

    def value(v) -> str:
        if isinstance(v, bool):
            return "true" if v else "false"
        if isinstance(v, (int, float)) and v == v and v not in (float("inf"), float("-inf")):
            return repr(v)
        if isinstance(v, list):
            return "[" + ", ".join(value(x) for x in v if x is not None) + "]"
        if isinstance(v, dict):
            return "{ " + ", ".join(f"{key(k)} = {value(x)}" for k, x in v.items() if x is not None) + " }"
        return json.dumps(_text(v), ensure_ascii=False)

    blocks = []
    for row in rows:
        blocks.append("[[rows]]\n" + "".join(f"{key(k)} = {value(v)}\n" for k, v in row.items() if v is not None))
    return "\n".join(blocks)


# ---------------------------------------------------------------- archives

def _check_paths(names: list[str], destination: Path) -> None:
    root = destination.resolve()
    for name in names:
        target = (destination / name).resolve()
        if target != root and root not in target.parents:
            raise ConversionError(_("Suspicious archive (paths outside the folder): refused."))


def _extraire(source: Path, destination: Path) -> None:
    ext = formats.ALIASES.get(formats.extension(source), formats.extension(source))
    if ext == "zip":
        with zipfile.ZipFile(source) as z:
            _check_paths(z.namelist(), destination)
            z.extractall(destination)
    elif ext == "7z":
        py7zr = _module("py7zr", _("Reading 7z archives"))
        with py7zr.SevenZipFile(source, "r") as z:
            _check_paths(z.getnames(), destination)
            z.extractall(path=destination)
    elif ext in ("gz", "bz2", "xz"):  # a single compressed file (e.g. notes.txt.gz)
        open_archive = {"gz": gzip.open, "bz2": bz2.open, "xz": lzma.open}[ext]
        with open_archive(source, "rb") as entry, (destination / formats.stem(source)).open("wb") as s:
            shutil.copyfileobj(entry, s)
    else:
        with tarfile.open(source) as t:
            t.extractall(destination, filter="data")


def _archive(source: Path, output: Path, target: str) -> None:
    with tempfile.TemporaryDirectory() as folder:
        content = Path(folder) / "contenu"
        content.mkdir()
        _extraire(source, content)
        if target == "zip":
            with zipfile.ZipFile(output, "w", zipfile.ZIP_DEFLATED) as z:
                for file in sorted(content.rglob("*")):
                    z.write(file, file.relative_to(content))
            return
        if target == "7z":
            py7zr = _module("py7zr", _("Creating 7z archives"))
            with py7zr.SevenZipFile(output, "w") as z:
                for element in sorted(content.iterdir()):
                    z.writeall(element, element.name) if element.is_dir() else z.write(element, element.name)
            return
        mode = {"tar": "w", "tar.gz": "w:gz", "tar.xz": "w:xz", "tar.bz2": "w:bz2"}[target]
        with tarfile.open(output, mode) as t:
            for element in sorted(content.iterdir()):
                t.add(element, arcname=element.name)


# ---------------------------------------------------------------- fonts (fontTools)

def _font(source: Path, output: Path, target: str) -> None:
    _module("fontTools", _("Font conversion"))
    from fontTools.ttLib import TTFont, TTLibError
    try:
        font = TTFont(str(source))
    except (TTLibError, ImportError) as exc:
        if "brotli" in str(exc).lower():
            raise ConversionError(_("{what}: unavailable ({module} module missing).",
                                     what=_("Reading WOFF2 fonts"), module="brotli")) from exc
        raise ConversionError(_("This font is damaged or of an unknown type.")) from exc
    if target == "ttf" and "glyf" not in font:
        raise ConversionError(_("This font uses PostScript outlines: choose OTF instead of TTF."))
    font.flavor = {"woff": "woff", "woff2": "woff2"}.get(target)
    if target == "woff2":
        _module("brotli", _("Creating WOFF2 fonts"))
    font.save(str(output))


# ---------------------------------------------------------------- images -> one PDF

def combine_pdf(sources: list[str | Path], base: Path | None = None, name: str | None = None) -> Path:
    """Several images -> one PDF, in the given order."""
    if not sources:
        raise ConversionError(_("No images to combine."))
    from PIL import ImageOps
    pages = [_aplatir(ImageOps.exif_transpose(_open_image(Path(s)))) for s in sources]
    folder = output_folder("Documents", base)
    output = free_path(folder, name or _("Combined images"), "pdf")
    pages[0].save(output, format="PDF", save_all=True, append_images=pages[1:])
    return output
