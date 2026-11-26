"""Real conversions, on real files created for the occasion."""

import json
import re
from pathlib import Path
import shutil
import subprocess
import tarfile
import zipfile

import pytest
from PIL import Image

from mutatio import APP_NAME, formats, tools
from mutatio.engine import ConversionError, Options, combine_pdf, convert

ffmpeg = tools.find("ffmpeg")
pandoc = tools.find("pandoc")


@pytest.fixture
def photo(tmp_path):
    path = tmp_path / "entrees" / "vacances.png"
    path.parent.mkdir()
    img = Image.new("RGBA", (1200, 800), (40, 120, 200, 255))
    img.paste((255, 200, 0, 128), (100, 100, 400, 400))
    img.save(path)
    return path


@pytest.fixture
def sound(tmp_path):
    if not ffmpeg:
        pytest.skip("ffmpeg absent")
    path = tmp_path / "entrees" / "podcast.wav"
    path.parent.mkdir(exist_ok=True)
    subprocess.run([ffmpeg, "-nostdin", "-y", "-f", "lavfi", "-i", "sine=frequency=440:duration=2",
                    str(path)], check=True, capture_output=True, stdin=subprocess.DEVNULL, timeout=120)
    return path


@pytest.fixture
def video(tmp_path):
    if not ffmpeg:
        pytest.skip("ffmpeg absent")
    path = tmp_path / "entrees" / "anniversaire.mov"
    path.parent.mkdir(exist_ok=True)
    subprocess.run([ffmpeg, "-nostdin", "-y", "-f", "lavfi", "-i", "testsrc=size=640x360:rate=24:duration=2",
                    "-f", "lavfi", "-i", "sine=duration=2", "-shortest",
                    "-c:v", "libx264", "-pix_fmt", "yuv420p", "-c:a", "aac", str(path)],
                   check=True, capture_output=True, stdin=subprocess.DEVNULL, timeout=120)
    return path


def base(tmp_path):
    return tmp_path / "Telechargements"


# ------------------------------------------------------------------ rangement

def test_stored_in_right_subfolder(tmp_path, photo):
    output = convert(photo, "webp", base=base(tmp_path))
    assert output == base(tmp_path) / APP_NAME / "Images" / "vacances.webp"
    assert Image.open(output).format == "WEBP"


def test_deleted_folders_are_recreated(tmp_path, photo):
    first = convert(photo, "jpg", base=base(tmp_path))
    shutil.rmtree(base(tmp_path) / APP_NAME)
    second = convert(photo, "jpg", base=base(tmp_path))
    assert second.exists() and second.parent.name == "Images"
    assert first == second  # same name, since the old one disappeared with the folder


def test_never_overwrites(tmp_path, photo):
    a = convert(photo, "png", base=base(tmp_path))
    b = convert(photo, "png", base=base(tmp_path))
    assert a.name == "vacances.png" and b.name == "vacances (2).png"


def test_no_partial_file_on_failure(tmp_path):
    fake = tmp_path / "abime.png"
    fake.write_bytes(b"pas une image")
    with pytest.raises(ConversionError):
        convert(fake, "webp", base=base(tmp_path))
    assert not list((base(tmp_path) / APP_NAME / "Images").glob("*"))


def test_target_refused(tmp_path, photo):
    with pytest.raises(ConversionError):
        convert(photo, "mp3", base=base(tmp_path))


# ------------------------------------------------------------------ images

@pytest.mark.parametrize("target,pillow_format", [
    ("webp", "WEBP"), ("jpg", "JPEG"), ("avif", "AVIF"), ("gif", "GIF"), ("bmp", "BMP"),
    ("tiff", "TIFF"), ("ico", "ICO"), ("png", "PNG"),
])
def test_images(tmp_path, photo, target, pillow_format):
    output = convert(photo, target, base=base(tmp_path))
    assert Image.open(output).format == pillow_format


def test_image_to_pdf_goes_to_documents(tmp_path, photo):
    output = convert(photo, "pdf", base=base(tmp_path))
    assert output.parent.name == "Documents" and output.read_bytes().startswith(b"%PDF")


def test_max_width(tmp_path, photo):
    output = convert(photo, "jpg", Options(max_width=600), base=base(tmp_path))
    assert Image.open(output).size == (600, 400)


def test_exif_removed_or_kept(tmp_path):
    source = tmp_path / "appareil.jpg"
    img = Image.new("RGB", (100, 100), "red")
    exif = Image.Exif()
    exif[0x010F] = "MarqueAppareil"
    img.save(source, exif=exif)
    without_exif = convert(source, "webp", Options(strip_metadata=True), base=base(tmp_path))
    with_exif = convert(source, "webp", Options(strip_metadata=False), base=base(tmp_path))
    assert not Image.open(without_exif).info.get("exif")
    assert Image.open(with_exif).getexif().get(0x010F) == "MarqueAppareil"


def test_animated_gif_stays_animated(tmp_path):
    source = tmp_path / "anim.gif"
    images = [Image.new("RGB", (50, 50), c) for c in ("red", "green", "blue")]
    images[0].save(source, save_all=True, append_images=images[1:], duration=100, loop=0)
    output = convert(source, "webp", base=base(tmp_path))
    assert Image.open(output).n_frames == 3


def test_combine_pdf(tmp_path, photo):
    output = combine_pdf([photo, photo], base=base(tmp_path), name="Scan")
    pages = re.findall(rb"/Type\s*/Page(?!s)", output.read_bytes())
    assert output.name == "Scan.pdf" and len(pages) == 2


# ------------------------------------------------------------------ audio / video

@pytest.mark.parametrize("target", ["mp3", "m4a", "flac", "ogg", "opus", "aiff"])
def test_audio(tmp_path, sound, target):
    steps = []
    output = convert(sound, target, base=base(tmp_path), progress=steps.append)
    assert output.parent.name == "Audio" and output.suffix == "." + target
    assert output.stat().st_size > 1000 and steps[-1] == 1.0


@pytest.mark.parametrize("target,folder", [
    ("mp4", "Vidéos"), ("webm", "Vidéos"), ("mkv", "Vidéos"), ("avi", "Vidéos"),
    ("gif", "Images"), ("mp3", "Audio"),
])
def test_video(tmp_path, video, target, folder):
    output = convert(video, target, Options(max_width=320), base=base(tmp_path))
    assert output.parent.name == folder and output.stat().st_size > 1000


def test_subtitles(tmp_path):
    if not ffmpeg:
        pytest.skip("ffmpeg absent")
    source = tmp_path / "film.srt"
    source.write_text("1\n00:00:01,000 --> 00:00:02,500\nBonjour !\n", encoding="utf-8")
    output = convert(source, "vtt", base=base(tmp_path))
    assert output.read_text(encoding="utf-8").startswith("WEBVTT") and output.parent.name == "Autres"


# ------------------------------------------------------------------ documents

@pytest.mark.skipif(not pandoc, reason="pandoc absent")
@pytest.mark.parametrize("target", ["docx", "odt", "html", "txt", "epub", "rtf", "tex", "rst"])
def test_documents(tmp_path, target):
    source = tmp_path / "notes.md"
    source.write_text("# Titre\n\nUn paragraphe avec des **accents** : éàù.\n", encoding="utf-8")
    output = convert(source, target, base=base(tmp_path))
    assert output.parent.name == "Documents" and output.stat().st_size > 20


@pytest.mark.skipif(not pandoc, reason="pandoc absent")
def test_docx_round_trip(tmp_path):
    source = tmp_path / "lettre.md"
    source.write_text("Chère Mamie, **bonjour** !\n", encoding="utf-8")
    docx = convert(source, "docx", base=base(tmp_path))
    text = convert(docx, "txt", base=base(tmp_path))
    assert "Chère Mamie" in text.read_text(encoding="utf-8")


# ------------------------------------------------------------------ data and archives

def test_csv_json_tsv(tmp_path):
    source = tmp_path / "contacts.csv"
    source.write_text("name;city\nAlice;Lille\nBéa;Lyon\n", encoding="utf-8")
    js = convert(source, "json", base=base(tmp_path))
    assert json.loads(js.read_text(encoding="utf-8")) == [
        {"name": "Alice", "city": "Lille"}, {"name": "Béa", "city": "Lyon"}]
    tsv = convert(js, "tsv", base=base(tmp_path))
    assert tsv.read_text(encoding="utf-8-sig").splitlines()[1] == "Alice\tLille"


def test_non_table_json_refused(tmp_path):
    source = tmp_path / "x.json"
    source.write_text("[1, 2, 3]", encoding="utf-8")
    with pytest.raises(ConversionError):
        convert(source, "csv", base=base(tmp_path))


def test_archives(tmp_path):
    source = tmp_path / "photos.zip"
    with zipfile.ZipFile(source, "w") as z:
        z.writestr("a.txt", "un")
        z.writestr("folder/b.txt", "two")
    tgz = convert(source, "tar.gz", base=base(tmp_path))
    assert tgz.name == "photos.tar.gz"
    with tarfile.open(tgz) as t:
        assert sorted(t.getnames()) == ["a.txt", "folder", "folder/b.txt"]
    back = convert(tgz, "zip", base=base(tmp_path))
    with zipfile.ZipFile(back) as z:
        assert z.read("folder/b.txt") == b"two"


def test_malicious_zip_refused(tmp_path):
    source = tmp_path / "piege.zip"
    with zipfile.ZipFile(source, "w") as z:
        z.writestr("../../evasion.txt", "non")
    with pytest.raises(ConversionError):
        convert(source, "tar", base=base(tmp_path))


# ------------------------------------------------------------------ catalogue

def test_catalogue():
    assert formats.extension("a/b/Photo.TAR.GZ") == "tar.gz"
    assert formats.stem("x/sauvegarde.tar.gz") == "sauvegarde"
    assert "png" not in formats.possible_outputs("logo.png")
    assert formats.possible_outputs("photo.jpeg")[0] == "webp" and "jpg" not in formats.possible_outputs("a.jpeg")
    assert formats.input_family("inconnu.xyz") is None
    assert formats.format_count() > 70


def test_damaged_video_clear_message(tmp_path):
    if not ffmpeg:
        pytest.skip("ffmpeg absent")
    source = tmp_path / "casse.mp4"
    source.write_bytes(b"\x00" * 5000)
    with pytest.raises(ConversionError, match="FFmpeg"):
        convert(source, "webm", base=base(tmp_path))


# ------------------------------------------------------------------ PDF

def text_pdf(path, pages):
    """Small valid PDF written by hand: one page per text (Helvetica font built into readers)."""
    objects = ["<< /Type /Catalog /Pages 2 0 R >>", None, "<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>"]
    children = []
    for text in pages:
        flux = f"BT /F1 24 Tf 72 720 Td ({text}) Tj ET".encode("latin-1")
        objects.append(f"<< /Length {len(flux)} >>\nstream\n".encode("latin-1") + flux + b"\nendstream")
        objects.append(f"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] /Contents {len(objects)} 0 R "
                      f"/Resources << /Font << /F1 3 0 R >> >> >>")
        children.append(f"{len(objects)} 0 R")
    objects[1] = f"<< /Type /Pages /Kids [{' '.join(children)}] /Count {len(pages)} >>"
    content, positions = b"%PDF-1.4\n", []
    for i, obj in enumerate(objects, 1):
        positions.append(len(content))
        body = obj if isinstance(obj, bytes) else obj.encode("latin-1")
        content += f"{i} 0 obj\n".encode() + body + b"\nendobj\n"
    xref = len(content)
    content += f"xref\n0 {len(objects) + 1}\n0000000000 65535 f \n".encode()
    content += b"".join(f"{p:010d} 00000 n \n".encode() for p in positions)
    content += f"trailer\n<< /Size {len(objects) + 1} /Root 1 0 R >>\nstartxref\n{xref}\n%%EOF\n".encode()
    path.write_bytes(content)
    return path


pdfium = pytest.importorskip("pypdfium2", reason="pypdfium2 absent")


def test_pdf_to_text(tmp_path):
    source = text_pdf(tmp_path / "facture.pdf", ["Bonjour Mutatio", "Seconde page"])
    output = convert(source, "txt", base=base(tmp_path))
    text = output.read_text(encoding="utf-8")
    assert output.parent.name == "Documents" and "Bonjour Mutatio" in text and "Seconde page" in text


def test_single_page_pdf_to_image(tmp_path):
    source = text_pdf(tmp_path / "recu.pdf", ["Une seule page"])
    output = convert(source, "png", Options(max_width=600), base=base(tmp_path))
    assert output.name == "recu.png" and Image.open(output).width == 600


def test_multi_page_pdf_to_folder(tmp_path):
    source = text_pdf(tmp_path / "contrat.pdf", ["A", "B", "C"])
    steps = []
    output = convert(source, "jpg", base=base(tmp_path), progress=steps.append)
    assert output.is_dir() and output.name == "contrat (PDF)" and output.parent.name == "Images"
    assert sorted(p.name for p in output.iterdir()) == ["contrat - 1.jpg", "contrat - 2.jpg", "contrat - 3.jpg"]
    assert steps[-1] == 1.0
    assert convert(source, "jpg", base=base(tmp_path)).name == "contrat (PDF) (2)"


def test_damaged_pdf(tmp_path):
    fake = tmp_path / "casse.pdf"
    fake.write_bytes(b"%PDF-1.4 n'importe quoi")
    with pytest.raises(ConversionError, match="abîmé"):
        convert(fake, "txt", base=base(tmp_path))


@pytest.mark.skipif(not (pandoc and tools.find("typst")), reason="pandoc ou typst absent")
def test_document_to_pdf(tmp_path):
    source = tmp_path / "lettre.md"
    source.write_text("# Titre\n\nUn paragraphe avec des accents : éàù.\n", encoding="utf-8")
    output = convert(source, "pdf", base=base(tmp_path))
    assert output.parent.name == "Documents" and output.read_bytes().startswith(b"%PDF")



def test_every_optional_module_is_bundled():
    """A module imported by name is invisible to PyInstaller: it must be listed so build.py bundles it."""
    from mutatio import engine
    source = Path(engine.__file__).read_text(encoding="utf-8")
    used = set(re.findall(r'_module\("([\w.]+)"', source))
    assert used and used <= set(engine.OPTIONAL_MODULES), used - set(engine.OPTIONAL_MODULES)
    build = (Path(__file__).resolve().parent.parent / "scripts" / "build.py").read_text(encoding="utf-8")
    assert "for module in OPTIONAL_MODULES" in build and '"--hidden-import", module' in build


def test_typst_layout_keeps_long_tables_readable():
    from mutatio import engine
    header = engine._typst_header()
    assert "#show figure: set block(breakable: true)" in header  # long tables continue on the next page
    assert "set align(left + top)" in header


@pytest.mark.skipif(not tools.find_libreoffice(), reason="LibreOffice missing")
def test_word_to_pdf_with_an_office_suite(tmp_path):
    import docx
    document = docx.Document()
    document.add_heading("Planning", level=1)
    table = document.add_table(rows=40, cols=2)
    for i, row in enumerate(table.rows):
        row.cells[0].text, row.cells[1].text = f"Ligne {i}", "Texte"
    source = tmp_path / "planning.docx"
    document.save(source)
    output = convert(source, "pdf", base=base(tmp_path))
    import pypdfium2
    pdf = pypdfium2.PdfDocument(str(output))
    assert len(pdf) >= 1 and "Ligne 39" in "".join(page.get_textpage().get_text_range() for page in pdf)
