"""The bridge used by the online version: same engine, same settings as the app."""

import pytest
from PIL import Image

from mutatio import engine, web_bridge
from mutatio.engine import ConversionError, Options


def test_route():
    assert web_bridge.route("photo.png", "webp") == "python"
    assert web_bridge.route("photo.heic", "jpg") == "python"  # pillow-heif exists for Pyodide
    assert web_bridge.route("drawing.svg", "png") == "svg"
    assert web_bridge.route("photo.cr2", "jpg") == "app"  # camera RAW: desktop only
    assert web_bridge.route("clip.mov", "mp4") == "ffmpeg"
    assert web_bridge.route("film.srt", "vtt") == "ffmpeg"
    assert web_bridge.route("notes.md", "docx") == "pandoc"
    assert web_bridge.route("notes.docx", "pdf") == "typst"
    assert web_bridge.route("plan.pdf", "svg") == "pdf"
    assert web_bridge.route("photos.7z", "zip") == "sevenzip"
    assert web_bridge.route("photos.zip", "7z") == "sevenzip"
    assert web_bridge.route("photos.zip", "tar.gz") == "python"
    assert web_bridge.route("table.csv", "xlsx") == "python"
    with pytest.raises(ConversionError):
        web_bridge.route("photo.png", "mp3")


def test_browser_typst_header():
    header = web_bridge.typst_header()
    assert '"DejaVu Sans", "Libertinus Serif"' in header and "breakable: true" in header


def test_ffmpeg_plan_matches_the_app():
    plan = web_bridge.ffmpeg_plan("song.wav", "mp3", {"quality": 82, "strip_metadata": True})
    before, args, _ = engine.ffmpeg_plan("song.wav", "mp3", Options(quality=82))
    assert plan["args"] == args and plan["before"] == before and plan["output"] == "song.mp3"
    assert web_bridge.ffmpeg_plan("clip.mov", "m4a")["format"] == "ipod"
    still = web_bridge.ffmpeg_plan("clip.mov", "jpg", {"max_width": 640}, duration=10.0)
    assert still["before"] == ["-ss", "5.000"] and "mjpeg" in still["args"]


def test_subtitle_plans():
    assert web_bridge.ffmpeg_plan("film.srt", "vtt")["format"] == "webvtt"
    text = web_bridge.ffmpeg_plan("film.srt", "txt")
    assert text["then"] == "text" and text["format"] == "srt"
    assert web_bridge.srt_to_text("1\n00:00:01,000 --> 00:00:02,000\n<i>Hello</i>\n") == "Hello\n"


def test_pandoc_plan():
    plan = web_bridge.pandoc_plan("notes.md", "html")
    assert plan["from"] == "markdown" and plan["to"] == "html" and plan["standalone"] and plan["embed-resources"]
    assert plan["output-file"] == "notes.html" and plan["metadata"] == {"pagetitle": "notes"}
    assert web_bridge.pandoc_plan("book.typ", "adoc")["to"] == "asciidoc"


def test_convert_and_combine(tmp_path, monkeypatch):
    monkeypatch.setattr(web_bridge, "OUTPUT", tmp_path / "out")
    source = tmp_path / "logo.png"
    Image.new("RGB", (40, 20), "purple").save(source)
    [result] = web_bridge.convert(str(source), "webp", {"quality": 70})
    assert result.endswith("logo.webp") and Image.open(result).size == (40, 20)
    second = tmp_path / "second.png"
    Image.new("RGB", (20, 20), "white").save(second)
    assert web_bridge.combine_pdf([str(source), str(second)]).endswith(".pdf")


def test_catalogue_is_complete():
    data = web_bridge.catalogue()
    assert data["format_count"] > 140
    assert {f["id"] for f in data["families"]} == set(engine.formats.OUTPUTS)
