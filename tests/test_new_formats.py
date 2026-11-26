"""Real conversions for the extended catalogue (every family, every new format)."""

import gzip
import importlib.util
import json
import subprocess
import zipfile

import pytest
from PIL import Image

from mutatio import formats, tools
from mutatio.engine import ConversionError, Options, convert
from test_engine import text_pdf

ffmpeg = tools.find("ffmpeg")
pandoc = tools.find("pandoc")


def present(module: str) -> bool:
    return importlib.util.find_spec(module) is not None


def base(tmp_path):
    return tmp_path / "Telechargements"


def run_ffmpeg(*arguments):
    subprocess.run([ffmpeg, "-nostdin", "-y", "-loglevel", "error", *map(str, arguments)],
                   check=True, capture_output=True, stdin=subprocess.DEVNULL, timeout=120)


@pytest.fixture
def photo(tmp_path):
    path = tmp_path / "entrees" / "logo.png"
    path.parent.mkdir(exist_ok=True)
    img = Image.new("RGBA", (300, 200), (40, 120, 200, 255))
    img.paste((255, 200, 0, 128), (20, 20, 120, 120))
    img.save(path)
    return path


@pytest.fixture
def clip(tmp_path):
    if not ffmpeg:
        pytest.skip("ffmpeg missing")
    path = tmp_path / "entrees" / "clip.mp4"
    path.parent.mkdir(exist_ok=True)
    run_ffmpeg("-f", "lavfi", "-i", "testsrc=size=320x240:rate=24:duration=2", "-f", "lavfi",
                  "-i", "sine=duration=2", "-shortest", "-c:v", "libx264", "-pix_fmt", "yuv420p",
                  "-c:a", "aac", path)
    return path


@pytest.fixture
def srt(tmp_path):
    path = tmp_path / "entrees" / "film.srt"
    path.parent.mkdir(exist_ok=True)
    path.write_text("1\n00:00:00,500 --> 00:00:01,500\n<i>Bonjour</i> à tous\n\n"
                      "2\n00:00:01,600 --> 00:00:02,000\nÇa va ?\n\n", encoding="utf-8")
    return path


@pytest.fixture
def table(tmp_path):
    path = tmp_path / "entrees" / "contacts.csv"
    path.parent.mkdir(exist_ok=True)
    path.write_text("name;age;code postal\nLouis;26;01234\nMaria;31;59700\n", encoding="utf-8")
    return path


# ------------------------------------------------------------------ catalogue

def test_every_output_has_family_and_label():
    for family, outputs in formats.OUTPUTS.items():
        assert family in formats.FAMILIES and outputs
        for target in outputs:
            assert formats.output_family(target) in formats.FOLDER_BY_FAMILY, target
            assert formats.label(target)


def test_no_conversion_to_same_format():
    assert "jpg" not in formats.possible_outputs("photo.JPEG")
    assert "tar.gz" not in formats.possible_outputs("sauvegarde.tgz")
    assert "yaml" not in formats.possible_outputs("config.yml")
    assert formats.input_family("vacances.CR2") == "image"
    assert formats.input_family("police.woff2") == "font"
    assert formats.format_count() > 140


# ------------------------------------------------------------------ images

@pytest.mark.parametrize("target, pillow_format", [("icns", "ICNS"), ("jp2", "JPEG2000"), ("qoi", "QOI"),
                                                  ("tga", "TGA"), ("tiff", "TIFF")])
def test_new_image_outputs(tmp_path, photo, target, pillow_format):
    output = convert(photo, target, base=base(tmp_path))
    assert output.suffix == f".{target}" and output.parent.name == "Images"
    assert Image.open(output).format == pillow_format


def test_icns_is_square(tmp_path, photo):
    with Image.open(convert(photo, "icns", base=base(tmp_path))) as icon:
        assert icon.width == icon.height


@pytest.mark.skipif(not present("pillow_heif"), reason="pillow-heif missing")
def test_heic_round_trip(tmp_path, photo):
    heic = convert(photo, "heic", base=base(tmp_path))
    assert convert(heic, "jpg", base=base(tmp_path)).suffix == ".jpg"


@pytest.mark.skipif(not present("pymupdf"), reason="PyMuPDF missing")
def test_svg_to_png(tmp_path):
    svg = tmp_path / "dessin.svg"
    svg.write_text('<svg xmlns="http://www.w3.org/2000/svg" width="100" height="50">'
                   '<rect width="100" height="50" fill="#8B7CF6"/></svg>', encoding="utf-8")
    with Image.open(convert(svg, "png", base=base(tmp_path))) as image:
        assert image.width >= 1000 and image.height * 2 == image.width


def test_svg_without_module_clear_message(tmp_path, monkeypatch):
    monkeypatch.setitem(__import__("sys").modules, "pymupdf", None)  # behave as if PyMuPDF were not installed
    svg = tmp_path / "dessin.svg"
    svg.write_text("<svg/>", encoding="utf-8")
    with pytest.raises(ConversionError, match="pymupdf"):
        convert(svg, "png", base=base(tmp_path))


# ------------------------------------------------------------------ audio / video

@pytest.mark.parametrize("target", ["aac", "wma", "ac3", "wv", "caf", "m4r", "mp2"])
def test_new_audio_outputs(tmp_path, target):
    if not ffmpeg:
        pytest.skip("ffmpeg missing")
    sound = tmp_path / "chanson.wav"
    run_ffmpeg("-f", "lavfi", "-i", "sine=duration=2", sound)
    output = convert(sound, target, base=base(tmp_path))
    assert output.parent.name == "Audio" and output.stat().st_size > 1000


@pytest.mark.parametrize("target", ["m4v", "wmv", "flv", "mpg", "ts", "3gp", "ogv", "webp"])
def test_new_video_outputs(tmp_path, clip, target):
    output = convert(clip, target, Options(max_width=160), base=base(tmp_path))
    assert output.stat().st_size > 1000


@pytest.mark.parametrize("target, pillow_format", [("jpg", "JPEG"), ("png", "PNG")])
def test_still_frame_capture(tmp_path, clip, target, pillow_format):
    output = convert(clip, target, base=base(tmp_path))
    assert output.parent.name == "Images"
    with Image.open(output) as image:
        assert image.format == pillow_format and image.size == (320, 240)


def test_subtitles_extracted_from_video(tmp_path, clip, srt):
    video = tmp_path / "entrees" / "avec sous-titres.mkv"
    run_ffmpeg("-i", clip, "-i", srt, "-map", "0", "-map", "1", "-c", "copy", "-c:s", "srt", video)
    output = convert(video, "srt", base=base(tmp_path))
    assert "Ça va ?" in output.read_text(encoding="utf-8")


def test_video_without_subtitles_clear_message(tmp_path, clip):
    with pytest.raises(ConversionError, match="sous-titres"):
        convert(clip, "srt", base=base(tmp_path))


# ------------------------------------------------------------------ subtitles

@pytest.mark.skipif(not ffmpeg, reason="ffmpeg missing")
def test_subtitles_to_text(tmp_path, srt):
    assert convert(srt, "txt", base=base(tmp_path)).read_text(encoding="utf-8") == "Bonjour à tous\nÇa va ?\n"


@pytest.mark.skipif(not ffmpeg, reason="ffmpeg missing")
@pytest.mark.parametrize("target, expected", [("lrc", "[00:00.50]"), ("ttml", "<tt"), ("vtt", "WEBVTT"),
                                            ("ass", "[Events]")])
def test_subtitle_formats(tmp_path, srt, target, expected):
    assert expected in convert(srt, target, base=base(tmp_path)).read_text(encoding="utf-8")


# ------------------------------------------------------------------ documents

@pytest.mark.skipif(not pandoc, reason="pandoc missing")
@pytest.mark.parametrize("target, expected", [("pptx", None), ("adoc", "== Partie"), ("org", "* Titre"),
                                            ("wiki", "== Partie"), ("dbk", "<section"), ("ipynb", "cells")])
def test_document_new_formats(tmp_path, target, expected):
    source = tmp_path / "notes.md"
    source.write_text("# Titre\n\nTexte.\n\n## Partie\n\n- un\n- deux\n", encoding="utf-8")
    output = convert(source, target, base=base(tmp_path))
    if expected is None:
        assert zipfile.is_zipfile(output)
    else:
        assert expected in output.read_text(encoding="utf-8")


# ------------------------------------------------------------------ PDF

def test_pdf_to_tiff(tmp_path):
    with Image.open(convert(text_pdf(tmp_path / "facture.pdf", ["Total"]), "tiff", base=base(tmp_path))) as i:
        assert i.format == "TIFF"


@pytest.mark.skipif(not present("pdf2docx"), reason="pdf2docx missing")
def test_pdf_to_word(tmp_path):
    import docx
    output = convert(text_pdf(tmp_path / "lettre.pdf", ["Bonjour Mamie"]), "docx", base=base(tmp_path))
    assert "Bonjour Mamie" in "\n".join(p.text for p in docx.Document(str(output)).paragraphs)


@pytest.mark.skipif(not (present("pdf2docx") and pandoc), reason="pdf2docx or pandoc missing")
@pytest.mark.parametrize("target", ["odt", "html", "md", "rtf"])
def test_pdf_to_documents(tmp_path, target):
    output = convert(text_pdf(tmp_path / "lettre.pdf", ["Bonjour Mamie"]), target, base=base(tmp_path))
    assert output.parent.name == "Documents"
    if target == "odt":  # a zip: check the text inside
        import zipfile
        with zipfile.ZipFile(output) as z:
            assert "Bonjour Mamie" in z.read("content.xml").decode("utf-8")
    else:  # a 15-byte Markdown file is fine: what matters is that the text came through
        assert "Bonjour Mamie" in output.read_text(encoding="utf-8")


@pytest.mark.skipif(not present("pymupdf"), reason="PyMuPDF missing")
def test_pdf_to_svg(tmp_path):
    output = convert(text_pdf(tmp_path / "plan.pdf", ["A", "B"]), "svg", base=base(tmp_path))
    assert output.is_dir() and sorted(p.suffix for p in output.iterdir()) == [".svg", ".svg"]


# ------------------------------------------------------------------ data

@pytest.mark.parametrize("target", ["xlsx", "ods", "json", "jsonl", "xml", "yaml", "toml", "tsv"])
def test_data_round_trip(tmp_path, table, target):
    if target == "ods" and not present("odf") or target == "xlsx" and not present("openpyxl") \
            or target == "yaml" and not present("yaml"):
        pytest.skip("module missing")
    output = convert(table, target, base=base(tmp_path))
    back = json.loads(convert(output, "json", base=base(tmp_path)).read_text(encoding="utf-8"))
    assert [row["name"] for row in back] == ["Louis", "Maria"]
    assert str(back[0]["code postal"]) == "01234"  # leading zero kept


def test_data_as_readable_table(tmp_path, table):
    page = convert(table, "html", base=base(tmp_path)).read_text(encoding="utf-8")
    assert "<th>code postal</th>" in page and "<td>Maria</td>" in page
    assert "| Louis | 26 | 01234 |" in convert(table, "md", base=base(tmp_path)).read_text(encoding="utf-8")


@pytest.mark.skipif(not present("openpyxl"), reason="openpyxl missing")
def test_excel_keeps_numbers(tmp_path, table):
    import openpyxl
    sheet = openpyxl.load_workbook(convert(table, "xlsx", base=base(tmp_path))).active
    assert sheet["B2"].value == 26 and sheet["C2"].value == "01234"


def test_nested_json_readable(tmp_path):
    source = tmp_path / "export.json"
    source.write_text(json.dumps({"version": 2, "clients": [{"name": "A"}, {"name": "B"}]}), encoding="utf-8")
    assert convert(source, "csv", base=base(tmp_path)).read_text(encoding="utf-8-sig").splitlines() == ["name", "A", "B"]


# ------------------------------------------------------------------ archives

def test_single_gz_file(tmp_path):
    source = tmp_path / "journal.txt.gz"
    with gzip.open(source, "wb") as f:
        f.write(b"bonjour")
    with zipfile.ZipFile(convert(source, "zip", base=base(tmp_path))) as z:
        assert z.read("journal.txt") == b"bonjour"


def test_zip_to_tar_bz2(tmp_path):
    import tarfile
    source = tmp_path / "photos.zip"
    with zipfile.ZipFile(source, "w") as z:
        z.writestr("ete/plage.txt", "soleil")
    with tarfile.open(convert(source, "tar.bz2", base=base(tmp_path))) as t:
        assert "ete/plage.txt" in t.getnames()


@pytest.mark.skipif(not present("py7zr"), reason="py7zr missing")
def test_7z_round_trip(tmp_path):
    source = tmp_path / "photos.zip"
    with zipfile.ZipFile(source, "w") as z:
        z.writestr("ete/plage.txt", "soleil")
    back = convert(convert(source, "7z", base=base(tmp_path)), "zip", base=base(tmp_path))
    with zipfile.ZipFile(back) as z:
        assert z.read("ete/plage.txt") == b"soleil"


# ------------------------------------------------------------------ fonts

def ttf_font(path):
    from fontTools.fontBuilder import FontBuilder
    from fontTools.pens.ttGlyphPen import TTGlyphPen
    fb = FontBuilder(1000, isTTF=True)
    fb.setupGlyphOrder([".notdef", "A"])
    fb.setupCharacterMap({ord("A"): "A"})
    pen = TTGlyphPen(None)
    pen.moveTo((100, 0)); pen.lineTo((500, 700)); pen.lineTo((900, 0)); pen.closePath()
    fb.setupGlyf({".notdef": TTGlyphPen(None).glyph(), "A": pen.glyph()})
    fb.setupHorizontalMetrics({".notdef": (500, 0), "A": (1000, 100)})
    fb.setupHorizontalHeader(ascent=800, descent=-200)
    fb.setupNameTable({"familyName": "Essai", "styleName": "Regular"})
    fb.setupOS2()
    fb.setupPost()
    fb.save(str(path))
    return path


@pytest.mark.skipif(not present("fontTools"), reason="fontTools missing")
def test_font_to_woff_and_back(tmp_path):
    from fontTools.ttLib import TTFont
    woff = convert(ttf_font(tmp_path / "Essai.ttf"), "woff", base=base(tmp_path))
    assert TTFont(str(woff)).flavor == "woff" and woff.parent.name == "Autres"
    ttf = convert(woff, "ttf", base=base(tmp_path))
    assert TTFont(str(ttf)).flavor is None and "glyf" in TTFont(str(ttf))


@pytest.mark.skipif(not (present("fontTools") and present("brotli")), reason="fontTools or brotli missing")
def test_font_to_woff2(tmp_path):
    from fontTools.ttLib import TTFont
    assert TTFont(str(convert(ttf_font(tmp_path / "Essai.ttf"), "woff2", base=base(tmp_path)))).flavor == "woff2"


def test_missing_module_clear_message(tmp_path, monkeypatch):
    import sys
    monkeypatch.setitem(sys.modules, "py7zr", None)  # behaves as if py7zr were not installed
    zip_ = tmp_path / "a.zip"
    with zipfile.ZipFile(zip_, "w") as z:
        z.writestr("x.txt", "x")
    with pytest.raises(ConversionError, match="py7zr"):
        convert(zip_, "7z", base=base(tmp_path))
