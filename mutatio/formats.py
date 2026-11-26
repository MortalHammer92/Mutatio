"""Format catalogue: what can be read, what can be produced, and where each result is stored."""

from __future__ import annotations

from pathlib import Path

# File families (internal key -> label shown in the interface)
FAMILIES = {
    "image": "Images",
    "audio": "Audio",
    "video": "Video",
    "document": "Documents",
    "pdf": "PDF",
    "data": "Data",
    "archive": "Archives",
    "subtitle": "Subtitles",
    "font": "Fonts",
}

# Sub-folder of Downloads/<App>/ chosen from the family of the PRODUCED file
FOLDER_BY_FAMILY = {
    "image": "Images",
    "audio": "Audio",
    "video": "Videos",
    "document": "Documents",
    "pdf": "Documents",
    "data": "Other",
    "archive": "Other",
    "subtitle": "Other",
    "font": "Other",
}

# Camera RAW photos (read with rawpy)
RAW = ["dng", "cr2", "cr3", "nef", "nrw", "arw", "srf", "sr2", "orf", "rw2", "raf", "pef", "srw", "x3f", "3fr", "iiq", "erf", "kdc", "mrw"]

INPUTS = {
    "image": ["png", "jpg", "jpeg", "jpe", "jfif", "webp", "gif", "bmp", "dib", "tif", "tiff", "ico", "cur",
              "icns", "avif", "heic", "heif", "tga", "ppm", "pgm", "pbm", "pnm", "psd", "dds", "jp2", "j2k",
              "jpx", "pcx", "sgi", "rgb", "qoi", "xbm", "xpm", "svg", *RAW],
    "audio": ["mp3", "wav", "flac", "ogg", "oga", "opus", "m4a", "m4b", "m4r", "aac", "wma", "aiff", "aif",
              "aifc", "ac3", "eac3", "dts", "amr", "mka", "caf", "mp2", "wv", "ape", "dsf", "tta", "au", "snd",
              "w64", "spx", "ra", "mpc", "voc"],
    "video": ["mp4", "mov", "mkv", "avi", "webm", "wmv", "asf", "flv", "f4v", "m4v", "mpg", "mpeg", "m2v",
              "3gp", "3g2", "ts", "mts", "m2ts", "ogv", "vob", "divx", "rm", "rmvb", "mxf", "dv"],
    "document": ["md", "markdown", "txt", "html", "htm", "xhtml", "docx", "odt", "epub", "rtf", "tex",
                 "latex", "rst", "org", "ipynb", "textile", "fb2", "opml", "typ", "dbk", "wiki", "mediawiki",
                 "muse", "t2t"],
    "pdf": ["pdf"],
    "data": ["csv", "tsv", "json", "jsonl", "ndjson", "xlsx", "xlsm", "ods", "xml", "yaml", "yml", "toml"],
    "archive": ["zip", "7z", "tar", "tar.gz", "tgz", "tar.bz2", "tbz2", "tar.xz", "txz", "gz", "bz2", "xz"],
    "subtitle": ["srt", "vtt", "ass", "ssa", "sub", "smi", "sami", "lrc"],
    "font": ["ttf", "otf", "woff", "woff2"],
}

# Output formats offered for each input family (the first one is the default)
OUTPUTS = {
    "image": ["webp", "png", "jpg", "avif", "heic", "gif", "bmp", "tiff", "ico", "icns", "jp2", "tga", "qoi",
              "pdf"],
    "audio": ["mp3", "m4a", "aac", "flac", "wav", "ogg", "opus", "aiff", "wma", "ac3", "wv", "caf", "m4r",
              "mp2"],
    "video": ["mp4", "webm", "mkv", "mov", "avi", "m4v", "wmv", "flv", "mpg", "ts", "3gp", "ogv",
              "gif", "webp",                                    # animations
              "mp3", "m4a", "aac", "ogg", "opus", "wav", "flac",  # sound only
              "jpg", "png",                                     # one still frame
              "srt"],                                           # embedded subtitles
    "document": ["docx", "pdf", "odt", "html", "md", "txt", "epub", "rtf", "pptx", "tex", "rst", "adoc",
                 "org", "typ", "fb2", "ipynb", "wiki", "dbk"],
    "pdf": ["docx", "odt", "rtf", "html", "md", "txt", "epub",  # editable text (layout rebuilt)
            "png", "jpg", "webp", "tiff", "svg"],               # one image per page
    "data": ["xlsx", "ods", "csv", "tsv", "json", "jsonl", "xml", "yaml", "toml", "html", "md"],
    "archive": ["zip", "7z", "tar.gz", "tar.xz", "tar.bz2", "tar"],
    "subtitle": ["srt", "vtt", "ass", "ttml", "lrc", "txt"],
    "font": ["woff2", "woff", "ttf", "otf"],
}

# Family of a PRODUCED format (used to pick the storage sub-folder)
_OUTPUT_FAMILY = {
    **{f: "image" for f in ("webp", "png", "jpg", "avif", "heic", "gif", "bmp", "tiff", "ico", "icns", "jp2",
                            "tga", "qoi", "svg")},
    **{f: "audio" for f in ("mp3", "m4a", "aac", "flac", "wav", "ogg", "opus", "aiff", "wma", "ac3", "wv",
                            "caf", "m4r", "mp2")},
    **{f: "video" for f in ("mp4", "webm", "mkv", "mov", "avi", "m4v", "wmv", "flv", "mpg", "ts", "3gp",
                            "ogv")},
    **{f: "document" for f in ("pdf", "docx", "odt", "html", "md", "txt", "epub", "rtf", "pptx", "tex", "rst",
                               "adoc", "org", "typ", "fb2", "ipynb", "wiki", "dbk")},
    **{f: "data" for f in ("xlsx", "ods", "csv", "tsv", "json", "jsonl", "xml", "yaml", "toml")},
    **{f: "archive" for f in ("zip", "7z", "tar.gz", "tar.xz", "tar.bz2", "tar")},
    **{f: "subtitle" for f in ("srt", "vtt", "ass", "ttml", "lrc")},
    **{f: "font" for f in ("woff2", "woff", "ttf", "otf")},
}

_DOUBLE_EXTENSIONS = ("tar.gz", "tar.bz2", "tar.xz")

# Spellings of the same format (so a .jpeg is never offered "JPG" as a conversion)
ALIASES = {"jpeg": "jpg", "jpe": "jpg", "jfif": "jpg", "tif": "tiff", "htm": "html", "xhtml": "html",
               "markdown": "md", "latex": "tex", "aif": "aiff", "aifc": "aiff", "heif": "heic", "j2k": "jp2",
               "jpx": "jp2", "oga": "ogg", "mpeg": "mpg", "mts": "ts", "m2ts": "ts", "tgz": "tar.gz",
               "tbz2": "tar.bz2", "txz": "tar.xz", "yml": "yaml", "ndjson": "jsonl", "mediawiki": "wiki",
               "sami": "smi", "ssa": "ass", "dib": "bmp", "xlsm": "xlsx"}


def extension(path: str | Path) -> str:
    """Lower-case extension without the dot. Handles double extensions (.tar.gz)."""
    name = Path(path).name.lower()
    for double in _DOUBLE_EXTENSIONS:
        if name.endswith("." + double):
            return double
    return Path(name).suffix[1:]


def stem(path: str | Path) -> str:
    name = Path(path).name
    ext = extension(path)
    return name[: -(len(ext) + 1)] if ext else name


def input_family(path: str | Path) -> str | None:
    ext = extension(path)
    for family, exts in INPUTS.items():
        if ext in exts:
            return family
    return None


def output_family(target_format: str) -> str:
    return _OUTPUT_FAMILY.get(target_format, "data")


def storage_folder(target_format: str) -> str:
    return FOLDER_BY_FAMILY[output_family(target_format)]


def possible_outputs(path: str | Path) -> list[str]:
    """Formats offered for this file, minus its own format (converting PNG to PNG is pointless)."""
    family = input_family(path)
    if family is None:
        return []
    ext = extension(path)
    ext = ALIASES.get(ext, ext)
    return [f for f in OUTPUTS[family] if f != ext]


def label(target_format: str) -> str:
    special = {"webp": "WebP", "opus": "Opus", "tar.gz": "TAR.GZ", "tar.xz": "TAR.XZ", "tar.bz2": "TAR.BZ2",
                "woff2": "WOFF2", "adoc": "AsciiDoc", "typ": "Typst", "wiki": "MediaWiki", "dbk": "DocBook",
                "ipynb": "Jupyter", "wv": "WavPack"}
    return special.get(target_format, target_format.upper())


def format_count() -> int:
    all_formats = {ALIASES.get(e, e) for exts in INPUTS.values() for e in exts} | set(_OUTPUT_FAMILY)
    return len(all_formats)
