"""Vraies conversions, sur de vrais fichiers créés pour l'occasion."""

import json
import re
import shutil
import subprocess
import tarfile
import zipfile

import pytest
from PIL import Image

from mutatio import NOM_APPLI, formats, outils
from mutatio.moteur import ErreurConversion, Options, assembler_pdf, convertir

ffmpeg = outils.trouver("ffmpeg")
pandoc = outils.trouver("pandoc")


@pytest.fixture
def photo(tmp_path):
    chemin = tmp_path / "entrees" / "vacances.png"
    chemin.parent.mkdir()
    img = Image.new("RGBA", (1200, 800), (40, 120, 200, 255))
    img.paste((255, 200, 0, 128), (100, 100, 400, 400))
    img.save(chemin)
    return chemin


@pytest.fixture
def son(tmp_path):
    if not ffmpeg:
        pytest.skip("ffmpeg absent")
    chemin = tmp_path / "entrees" / "podcast.wav"
    chemin.parent.mkdir(exist_ok=True)
    subprocess.run([ffmpeg, "-nostdin", "-y", "-f", "lavfi", "-i", "sine=frequency=440:duration=2",
                    str(chemin)], check=True, capture_output=True, stdin=subprocess.DEVNULL, timeout=120)
    return chemin


@pytest.fixture
def video(tmp_path):
    if not ffmpeg:
        pytest.skip("ffmpeg absent")
    chemin = tmp_path / "entrees" / "anniversaire.mov"
    chemin.parent.mkdir(exist_ok=True)
    subprocess.run([ffmpeg, "-nostdin", "-y", "-f", "lavfi", "-i", "testsrc=size=640x360:rate=24:duration=2",
                    "-f", "lavfi", "-i", "sine=duration=2", "-shortest",
                    "-c:v", "libx264", "-pix_fmt", "yuv420p", "-c:a", "aac", str(chemin)],
                   check=True, capture_output=True, stdin=subprocess.DEVNULL, timeout=120)
    return chemin


def base(tmp_path):
    return tmp_path / "Telechargements"


# ------------------------------------------------------------------ rangement

def test_range_dans_le_bon_sous_dossier(tmp_path, photo):
    sortie = convertir(photo, "webp", base=base(tmp_path))
    assert sortie == base(tmp_path) / NOM_APPLI / "Images" / "vacances.webp"
    assert Image.open(sortie).format == "WEBP"


def test_dossiers_supprimes_sont_recrees(tmp_path, photo):
    premier = convertir(photo, "jpg", base=base(tmp_path))
    shutil.rmtree(base(tmp_path) / NOM_APPLI)
    second = convertir(photo, "jpg", base=base(tmp_path))
    assert second.exists() and second.parent.name == "Images"
    assert premier == second  # même nom, puisque l'ancien a disparu avec le dossier


def test_n_ecrase_jamais(tmp_path, photo):
    a = convertir(photo, "png", base=base(tmp_path))
    b = convertir(photo, "png", base=base(tmp_path))
    assert a.name == "vacances.png" and b.name == "vacances (2).png"


def test_aucun_fichier_partiel_en_cas_d_echec(tmp_path):
    faux = tmp_path / "abime.png"
    faux.write_bytes(b"pas une image")
    with pytest.raises(ErreurConversion):
        convertir(faux, "webp", base=base(tmp_path))
    assert not list((base(tmp_path) / NOM_APPLI / "Images").glob("*"))


def test_cible_refusee(tmp_path, photo):
    with pytest.raises(ErreurConversion):
        convertir(photo, "mp3", base=base(tmp_path))


# ------------------------------------------------------------------ images

@pytest.mark.parametrize("cible,format_pillow", [
    ("webp", "WEBP"), ("jpg", "JPEG"), ("avif", "AVIF"), ("gif", "GIF"), ("bmp", "BMP"),
    ("tiff", "TIFF"), ("ico", "ICO"), ("png", "PNG"),
])
def test_images(tmp_path, photo, cible, format_pillow):
    sortie = convertir(photo, cible, base=base(tmp_path))
    assert Image.open(sortie).format == format_pillow


def test_image_vers_pdf_va_dans_documents(tmp_path, photo):
    sortie = convertir(photo, "pdf", base=base(tmp_path))
    assert sortie.parent.name == "Documents" and sortie.read_bytes().startswith(b"%PDF")


def test_largeur_max(tmp_path, photo):
    sortie = convertir(photo, "jpg", Options(largeur_max=600), base=base(tmp_path))
    assert Image.open(sortie).size == (600, 400)


def test_exif_retire_ou_garde(tmp_path):
    source = tmp_path / "appareil.jpg"
    img = Image.new("RGB", (100, 100), "red")
    exif = Image.Exif()
    exif[0x010F] = "MarqueAppareil"
    img.save(source, exif=exif)
    sans = convertir(source, "webp", Options(retirer_meta=True), base=base(tmp_path))
    avec = convertir(source, "webp", Options(retirer_meta=False), base=base(tmp_path))
    assert not Image.open(sans).info.get("exif")
    assert Image.open(avec).getexif().get(0x010F) == "MarqueAppareil"


def test_gif_anime_reste_anime(tmp_path):
    source = tmp_path / "anim.gif"
    images = [Image.new("RGB", (50, 50), c) for c in ("red", "green", "blue")]
    images[0].save(source, save_all=True, append_images=images[1:], duration=100, loop=0)
    sortie = convertir(source, "webp", base=base(tmp_path))
    assert Image.open(sortie).n_frames == 3


def test_assembler_pdf(tmp_path, photo):
    sortie = assembler_pdf([photo, photo], base=base(tmp_path), nom="Scan")
    pages = re.findall(rb"/Type\s*/Page(?!s)", sortie.read_bytes())
    assert sortie.name == "Scan.pdf" and len(pages) == 2


# ------------------------------------------------------------------ audio / vidéo

@pytest.mark.parametrize("cible", ["mp3", "m4a", "flac", "ogg", "opus", "aiff"])
def test_audio(tmp_path, son, cible):
    etapes = []
    sortie = convertir(son, cible, base=base(tmp_path), progression=etapes.append)
    assert sortie.parent.name == "Audio" and sortie.suffix == "." + cible
    assert sortie.stat().st_size > 1000 and etapes[-1] == 1.0


@pytest.mark.parametrize("cible,dossier", [
    ("mp4", "Vidéos"), ("webm", "Vidéos"), ("mkv", "Vidéos"), ("avi", "Vidéos"),
    ("gif", "Images"), ("mp3", "Audio"),
])
def test_video(tmp_path, video, cible, dossier):
    sortie = convertir(video, cible, Options(largeur_max=320), base=base(tmp_path))
    assert sortie.parent.name == dossier and sortie.stat().st_size > 1000


def test_sous_titres(tmp_path):
    if not ffmpeg:
        pytest.skip("ffmpeg absent")
    source = tmp_path / "film.srt"
    source.write_text("1\n00:00:01,000 --> 00:00:02,500\nBonjour !\n", encoding="utf-8")
    sortie = convertir(source, "vtt", base=base(tmp_path))
    assert sortie.read_text(encoding="utf-8").startswith("WEBVTT") and sortie.parent.name == "Autres"


# ------------------------------------------------------------------ documents

@pytest.mark.skipif(not pandoc, reason="pandoc absent")
@pytest.mark.parametrize("cible", ["docx", "odt", "html", "txt", "epub", "rtf", "tex", "rst"])
def test_documents(tmp_path, cible):
    source = tmp_path / "notes.md"
    source.write_text("# Titre\n\nUn paragraphe avec des **accents** : éàù.\n", encoding="utf-8")
    sortie = convertir(source, cible, base=base(tmp_path))
    assert sortie.parent.name == "Documents" and sortie.stat().st_size > 20


@pytest.mark.skipif(not pandoc, reason="pandoc absent")
def test_docx_aller_retour(tmp_path):
    source = tmp_path / "lettre.md"
    source.write_text("Chère Mamie, **bonjour** !\n", encoding="utf-8")
    docx = convertir(source, "docx", base=base(tmp_path))
    texte = convertir(docx, "txt", base=base(tmp_path))
    assert "Chère Mamie" in texte.read_text(encoding="utf-8")


# ------------------------------------------------------------------ données et archives

def test_csv_json_tsv(tmp_path):
    source = tmp_path / "contacts.csv"
    source.write_text("nom;ville\nAlice;Lille\nBéa;Lyon\n", encoding="utf-8")
    js = convertir(source, "json", base=base(tmp_path))
    assert json.loads(js.read_text(encoding="utf-8")) == [
        {"nom": "Alice", "ville": "Lille"}, {"nom": "Béa", "ville": "Lyon"}]
    tsv = convertir(js, "tsv", base=base(tmp_path))
    assert tsv.read_text(encoding="utf-8-sig").splitlines()[1] == "Alice\tLille"


def test_json_non_tableau_refuse(tmp_path):
    source = tmp_path / "x.json"
    source.write_text("[1, 2, 3]", encoding="utf-8")
    with pytest.raises(ErreurConversion):
        convertir(source, "csv", base=base(tmp_path))


def test_archives(tmp_path):
    source = tmp_path / "photos.zip"
    with zipfile.ZipFile(source, "w") as z:
        z.writestr("a.txt", "un")
        z.writestr("dossier/b.txt", "deux")
    tgz = convertir(source, "tar.gz", base=base(tmp_path))
    assert tgz.name == "photos.tar.gz"
    with tarfile.open(tgz) as t:
        assert sorted(t.getnames()) == ["a.txt", "dossier", "dossier/b.txt"]
    retour = convertir(tgz, "zip", base=base(tmp_path))
    with zipfile.ZipFile(retour) as z:
        assert z.read("dossier/b.txt") == b"deux"


def test_zip_malveillant_refuse(tmp_path):
    source = tmp_path / "piege.zip"
    with zipfile.ZipFile(source, "w") as z:
        z.writestr("../../evasion.txt", "non")
    with pytest.raises(ErreurConversion):
        convertir(source, "tar", base=base(tmp_path))


# ------------------------------------------------------------------ catalogue

def test_catalogue():
    assert formats.extension("a/b/Photo.TAR.GZ") == "tar.gz"
    assert formats.nom_sans_extension("x/sauvegarde.tar.gz") == "sauvegarde"
    assert "png" not in formats.sorties_possibles("logo.png")
    assert formats.sorties_possibles("photo.jpeg")[0] == "webp" and "jpg" not in formats.sorties_possibles("a.jpeg")
    assert formats.famille_entree("inconnu.xyz") is None
    assert formats.nombre_de_formats() > 70


def test_video_abimee_message_clair(tmp_path):
    if not ffmpeg:
        pytest.skip("ffmpeg absent")
    source = tmp_path / "casse.mp4"
    source.write_bytes(b"\x00" * 5000)
    with pytest.raises(ErreurConversion, match="FFmpeg"):
        convertir(source, "webm", base=base(tmp_path))


# ------------------------------------------------------------------ PDF

def pdf_texte(chemin, pages):
    """Petit PDF valide écrit à la main : une page par texte (police Helvetica intégrée aux lecteurs)."""
    objets = ["<< /Type /Catalog /Pages 2 0 R >>", None, "<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>"]
    enfants = []
    for texte in pages:
        flux = f"BT /F1 24 Tf 72 720 Td ({texte}) Tj ET".encode("latin-1")
        objets.append(f"<< /Length {len(flux)} >>\nstream\n".encode("latin-1") + flux + b"\nendstream")
        objets.append(f"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] /Contents {len(objets)} 0 R "
                      f"/Resources << /Font << /F1 3 0 R >> >> >>")
        enfants.append(f"{len(objets)} 0 R")
    objets[1] = f"<< /Type /Pages /Kids [{' '.join(enfants)}] /Count {len(pages)} >>"
    contenu, positions = b"%PDF-1.4\n", []
    for i, objet in enumerate(objets, 1):
        positions.append(len(contenu))
        corps = objet if isinstance(objet, bytes) else objet.encode("latin-1")
        contenu += f"{i} 0 obj\n".encode() + corps + b"\nendobj\n"
    xref = len(contenu)
    contenu += f"xref\n0 {len(objets) + 1}\n0000000000 65535 f \n".encode()
    contenu += b"".join(f"{p:010d} 00000 n \n".encode() for p in positions)
    contenu += f"trailer\n<< /Size {len(objets) + 1} /Root 1 0 R >>\nstartxref\n{xref}\n%%EOF\n".encode()
    chemin.write_bytes(contenu)
    return chemin


pdfium = pytest.importorskip("pypdfium2", reason="pypdfium2 absent")


def test_pdf_vers_texte(tmp_path):
    source = pdf_texte(tmp_path / "facture.pdf", ["Bonjour Mutatio", "Seconde page"])
    sortie = convertir(source, "txt", base=base(tmp_path))
    texte = sortie.read_text(encoding="utf-8")
    assert sortie.parent.name == "Documents" and "Bonjour Mutatio" in texte and "Seconde page" in texte


def test_pdf_une_page_vers_image(tmp_path):
    source = pdf_texte(tmp_path / "recu.pdf", ["Une seule page"])
    sortie = convertir(source, "png", Options(largeur_max=600), base=base(tmp_path))
    assert sortie.name == "recu.png" and Image.open(sortie).width == 600


def test_pdf_plusieurs_pages_vers_dossier(tmp_path):
    source = pdf_texte(tmp_path / "contrat.pdf", ["A", "B", "C"])
    etapes = []
    sortie = convertir(source, "jpg", base=base(tmp_path), progression=etapes.append)
    assert sortie.is_dir() and sortie.name == "contrat (PDF)" and sortie.parent.name == "Images"
    assert sorted(p.name for p in sortie.iterdir()) == ["contrat - 1.jpg", "contrat - 2.jpg", "contrat - 3.jpg"]
    assert etapes[-1] == 1.0
    assert convertir(source, "jpg", base=base(tmp_path)).name == "contrat (PDF) (2)"


def test_pdf_abime(tmp_path):
    faux = tmp_path / "casse.pdf"
    faux.write_bytes(b"%PDF-1.4 n'importe quoi")
    with pytest.raises(ErreurConversion, match="abîmé"):
        convertir(faux, "txt", base=base(tmp_path))


@pytest.mark.skipif(not (pandoc and outils.trouver("typst")), reason="pandoc ou typst absent")
def test_document_vers_pdf(tmp_path):
    source = tmp_path / "lettre.md"
    source.write_text("# Titre\n\nUn paragraphe avec des accents : éàù.\n", encoding="utf-8")
    sortie = convertir(source, "pdf", base=base(tmp_path))
    assert sortie.parent.name == "Documents" and sortie.read_bytes().startswith(b"%PDF")
