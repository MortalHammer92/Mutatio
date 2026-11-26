"""Bridge for the online version (docs/): the same engine, run in the browser by Pyodide.

The browser cannot start programs, so FFmpeg and Pandoc are their WebAssembly builds, driven from
JavaScript. This module tells JavaScript which engine to use and with which settings, so the
online version converts exactly like the desktop app. Everything else (images, data, archives,
fonts) is converted here by the real engine.
"""

from __future__ import annotations

from pathlib import Path

from . import engine, formats, i18n
from .engine import ConversionError, Options

OUTPUT = Path("/mutatio_output")  # virtual folder inside the browser, never on the user's disk

# Inputs the browser cannot decode (camera RAW photos need LibRaw)
APP_ONLY_INPUTS = tuple(formats.RAW)


def set_language(code: str) -> str:
    return i18n.choose(code)


def catalogue() -> dict:
    """Everything the interface needs to list families and formats."""
    return {
        "families": [{"id": f, "label": formats.FAMILIES[f],
                      "outputs": [{"id": o, "label": formats.label(o)} for o in formats.OUTPUTS[f]]}
                     for f in formats.OUTPUTS],
        "format_count": formats.format_count(),
    }


def describe(name: str) -> dict:
    """Family, possible outputs and storage folder of a file, from its name alone."""
    family = formats.input_family(name)
    return {"family": family, "ext": formats.extension(name), "targets": formats.possible_outputs(name)}


def folder_for(target: str) -> str:
    return i18n.folder_name(formats.storage_folder(target))


def route(name: str, target: str) -> str:
    """Which engine converts this file online.

    python (this engine, in Pyodide), ffmpeg, pandoc, typst (documents to PDF), pdf (PDF.js and MuPDF),
    svg (drawn by the browser, then this engine), sevenzip (7-Zip) or app (desktop only).
    website/online.js follows the same rules.
    """
    family = formats.input_family(name)
    ext = formats.extension(name)
    if family is None or target not in formats.OUTPUTS[family]:
        raise ConversionError(i18n._("This file can't be converted to {format}.", format=formats.label(target)))
    if ext in APP_ONLY_INPUTS:
        return "app"
    if family == "image" and ext == "svg":
        return "svg"
    if family == "archive" and "7z" in (ext, target):
        return "sevenzip"
    if family in ("audio", "video", "subtitle"):
        return "ffmpeg"
    if family == "document":
        return "typst" if target == "pdf" else "pandoc"
    if family == "pdf":
        return "pdf"
    return "python"


def typst_header() -> str:
    """The app's Typst layout settings, with fonts that exist in the browser build of Typst."""
    return engine._typst_header(fonts=("DejaVu Sans", "Libertinus Serif"))


def _options(values: dict | None) -> Options:
    values = values or {}
    return Options(quality=int(values.get("quality", 82)), max_width=int(values.get("max_width") or 0) or None,
                   strip_metadata=bool(values.get("strip_metadata", True)))


def ffmpeg_plan(name: str, target: str, options: dict | None = None, duration: float | None = None) -> dict:
    """Arguments for FFmpeg (browser build), with the same settings as the app."""
    family = formats.input_family(name)
    stem = formats.stem(name)
    if family == "subtitle":
        if target == "txt":  # SRT first; JavaScript then calls srt_to_text()
            return {"before": [], "args": [], "format": "srt", "output": f"{stem}.srt", "then": "text"}
        return {"before": [], "args": engine.SUBTITLE_CODECS.get(target, []),
                "format": engine._CONTAINER.get(target, target), "output": f"{stem}.{target}", "then": None}
    before, args, _duration = engine.ffmpeg_plan(name, target, _options(options), duration)
    return {"before": before, "args": args, "format": engine._CONTAINER.get(target, target),
            "output": f"{stem}.{target}", "then": None}


def srt_to_text(srt: str) -> str:
    return engine.srt_to_text(srt)


def pandoc_plan(name: str, target: str) -> dict:
    """Options for pandoc.wasm, with the same settings as the app."""
    settings = engine.pandoc_options(name, target)
    options = {"from": settings["from"], "to": settings["to"], "standalone": settings["standalone"],
               "output-file": f"{formats.stem(name)}.{target}"}
    if settings["metadata"]:
        options["metadata"] = settings["metadata"]
    if settings["embed-resources"]:
        options["embed-resources"] = True
    return options


def convert(path: str, target: str, options: dict | None = None) -> list[str]:
    """Convert a file already written to Pyodide's virtual disk; returns the files produced."""
    result = engine.convert(path, target, _options(options), base=OUTPUT)
    return sorted(str(p) for p in result.rglob("*") if p.is_file()) if result.is_dir() else [str(result)]


def combine_pdf(paths: list[str]) -> str:
    return str(engine.combine_pdf(paths, base=OUTPUT))
