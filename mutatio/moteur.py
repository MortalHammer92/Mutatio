"""Le moteur : convertit UN fichier vers UN format, et range le résultat au bon endroit."""

from __future__ import annotations

import csv
import io
import json
import re
import shutil
import tarfile
import tempfile
import zipfile
from dataclasses import dataclass
from pathlib import Path
from typing import Callable

from . import formats, outils
from .dossiers import chemin_libre, dossier_sortie
from .langues import _

Progression = Callable[[float], None]
_LIGNE_PROGRES = re.compile(r"^[a-z0-9_]+=\S*$")  # lignes "-progress" de FFmpeg : out_time_us=123…


class ErreurConversion(Exception):
    """Message lisible par l'utilisateur, en français."""


@dataclass
class Options:
    qualite: int = 82            # 40 à 100
    largeur_max: int | None = None  # images et vidéos : réduire si plus large
    retirer_meta: bool = True    # GPS, appareil photo, date...


def convertir(source: str | Path, cible: str, options: Options | None = None,
              base: Path | None = None, progression: Progression | None = None) -> Path:
    """Convertit `source` en `cible` (ex. "webp") et renvoie le chemin du fichier créé."""
    source = Path(source)
    options = options or Options()
    progression = progression or (lambda _p: None)
    if not source.is_file():
        raise ErreurConversion(_("Le fichier n'existe plus à cet endroit."))
    famille = formats.famille_entree(source)
    if famille is None:
        raise ErreurConversion(_("Format .{ext} pas encore pris en charge.", ext=formats.extension(source)))
    if cible not in formats.SORTIES[famille]:
        raise ErreurConversion(_("Impossible de convertir ce fichier en {format}.", format=formats.libelle(cible)))

    dossier = dossier_sortie(formats.dossier_rangement(cible), base)  # recréé s'il a disparu
    if famille == "pdf" and cible != "txt":
        return _pdf_en_images(source, dossier, cible, options, progression)
    sortie = chemin_libre(dossier, formats.nom_sans_extension(source), cible)
    temporaire = sortie.with_name(sortie.name + ".partiel")  # jamais de fichier à moitié écrit
    try:
        if famille == "image":
            _image(source, temporaire, cible, options)
        elif famille in ("audio", "video", "soustitre"):
            _ffmpeg(source, temporaire, cible, famille, options, progression)
        elif famille == "document":
            _pandoc(source, temporaire, cible)
        elif famille == "pdf":
            _pdf_en_texte(source, temporaire)
        elif famille == "donnees":
            _donnees(source, temporaire, cible)
        elif famille == "archive":
            _archive(source, temporaire, cible)
        temporaire.replace(sortie)
    except ErreurConversion:
        temporaire.unlink(missing_ok=True)
        raise
    except Exception as exc:
        temporaire.unlink(missing_ok=True)
        raise ErreurConversion(_("La conversion a échoué : {erreur}", erreur=exc)) from exc
    progression(1.0)
    return sortie


# ---------------------------------------------------------------- images (Pillow)

def _ouvrir_image(source: Path):
    from PIL import Image
    if formats.extension(source) in ("heic", "heif"):
        try:
            import pillow_heif
            pillow_heif.register_heif_opener()
        except ImportError as exc:
            raise ErreurConversion(_("Lecture des photos HEIC indisponible (module pillow-heif absent).")) from exc
    return Image.open(source)


def _image(source: Path, sortie: Path, cible: str, options: Options) -> None:
    from PIL import Image, ImageOps

    img = _ouvrir_image(source)
    exif = img.info.get("exif")
    anime = getattr(img, "is_animated", False) and cible in ("gif", "webp")

    def preparer(image):
        image = ImageOps.exif_transpose(image)
        if options.largeur_max and image.width > options.largeur_max:
            hauteur = round(image.height * options.largeur_max / image.width)
            image = image.resize((options.largeur_max, hauteur), Image.LANCZOS)
        return image

    pillow_format = {"jpg": "JPEG", "tiff": "TIFF", "pdf": "PDF"}.get(cible, cible.upper())
    params: dict = {}
    if cible in ("jpg", "webp", "avif"):
        params["quality"] = options.qualite
    if cible == "jpg":
        params["optimize"] = True
    if cible == "png":
        params["optimize"] = True
    if exif and not options.retirer_meta and cible in ("jpg", "webp", "png", "tiff", "avif"):
        params["exif"] = exif

    if anime:
        images = []
        for i in range(img.n_frames):
            img.seek(i)
            images.append(preparer(img.convert("RGBA")))
        images[0].save(sortie, format=pillow_format, save_all=True, append_images=images[1:],
                       loop=img.info.get("loop", 0), duration=img.info.get("duration", 100), **params)
        return

    img = preparer(img)
    if cible in ("jpg", "bmp", "pdf"):  # pas de transparence : fond blanc
        img = _aplatir(img)
    elif cible == "gif":
        img = img.convert("RGBA") if img.mode in ("RGBA", "LA", "P") else img.convert("RGB")
    elif img.mode not in ("RGB", "RGBA", "L", "LA"):
        img = img.convert("RGBA" if "A" in img.getbands() or img.mode == "P" else "RGB")
    if cible == "ico":
        cote = min(256, max(img.size))
        params["sizes"] = [(s, s) for s in (16, 24, 32, 48, 64, 128, 256) if s <= cote]
    img.save(sortie, format=pillow_format, **params)


def _aplatir(img):
    from PIL import Image
    if img.mode in ("RGBA", "LA", "P"):
        img = img.convert("RGBA")
        fond = Image.new("RGB", img.size, (255, 255, 255))
        fond.paste(img, mask=img.getchannel("A"))
        return fond
    return img.convert("RGB")


# ---------------------------------------------------------------- audio / vidéo (FFmpeg)

def _echelle(qualite: int, pire: float, meilleure: float) -> float:
    """Transforme la qualité 40..100 de l'interface en réglage du moteur."""
    t = (max(40, min(100, qualite)) - 40) / 60
    return pire + (meilleure - pire) * t


def _arguments_ffmpeg(cible: str, famille: str, options: Options) -> list[str]:
    q = options.qualite
    debit = f"{round(_echelle(q, 96, 320) / 32) * 32}k"
    audio = {
        "mp3": ["-c:a", "libmp3lame", "-q:a", str(round(_echelle(q, 7, 0)))],
        "m4a": ["-c:a", "aac", "-b:a", debit],
        "ogg": ["-c:a", "libvorbis", "-q:a", str(round(_echelle(q, 3, 9)))],
        "opus": ["-c:a", "libopus", "-b:a", f"{round(_echelle(q, 64, 192))}k"],
        "flac": ["-c:a", "flac"],
        "wav": ["-c:a", "pcm_s16le"],
        "aiff": ["-c:a", "pcm_s16be"],
    }
    if cible in audio:
        return ["-vn", *audio[cible]] + (["-map_metadata", "-1"] if options.retirer_meta else [])
    if famille == "soustitre":
        return []

    echelle = []
    if options.largeur_max:
        echelle = ["-vf", f"scale='min({options.largeur_max},iw)':-2"]
    crf_x264 = str(round(_echelle(q, 32, 18)))
    meta = ["-map_metadata", "-1"] if options.retirer_meta else []
    if cible == "gif":
        largeur = min(options.largeur_max or 480, 640)
        filtre = (f"fps=12,scale='min({largeur},iw)':-1:flags=lanczos,split[a][b];"
                  "[a]palettegen[p];[b][p]paletteuse")
        return ["-vf", filtre, "-loop", "0", "-an"]
    if cible in ("mp4", "mov", "mkv"):
        args = ["-c:v", "libx264", "-preset", "veryfast", "-crf", crf_x264, "-pix_fmt", "yuv420p",
                "-c:a", "aac", "-b:a", "160k"]
        if cible in ("mp4", "mov"):
            args += ["-movflags", "+faststart"]
        return args + echelle + meta
    if cible == "webm":
        return ["-c:v", "libvpx-vp9", "-crf", str(round(_echelle(q, 42, 24))), "-b:v", "0",
                "-deadline", "good", "-cpu-used", "5", "-row-mt", "1",
                "-c:a", "libopus", "-b:a", "128k"] + echelle + meta
    if cible == "avi":
        return ["-c:v", "mpeg4", "-q:v", str(round(_echelle(q, 10, 2))),
                "-c:a", "libmp3lame", "-q:a", "2"] + echelle + meta
    raise ErreurConversion(_("Sortie {format} inconnue.", format=formats.libelle(cible)))


def _duree(source: Path) -> float | None:
    ffprobe = outils.trouver("ffprobe")
    if not ffprobe:
        return None
    resultat = outils.lancer([ffprobe, "-v", "error", "-show_entries", "format=duration",
                              "-of", "default=nw=1:nk=1", str(source)])
    try:
        return float(resultat.stdout.strip())
    except ValueError:
        return None


def _ffmpeg(source: Path, sortie: Path, cible: str, famille: str, options: Options,
            progression: Progression) -> None:
    ffmpeg = outils.trouver("ffmpeg")
    if not ffmpeg:
        raise ErreurConversion(_("Moteur audio/vidéo (FFmpeg) introuvable."))
    # Le fichier temporaire finit par ".partiel" : on dit à FFmpeg quel format écrire.
    format_force = {"m4a": "ipod", "mkv": "matroska", "vtt": "webvtt"}.get(cible, cible)
    commande = [ffmpeg, "-hide_banner", "-nostdin", "-loglevel", "error", "-y", "-i", str(source),
                *_arguments_ffmpeg(cible, famille, options),
                "-progress", "pipe:1", "-nostats", "-f", format_force, str(sortie)]
    duree = _duree(source) if famille != "soustitre" else None
    processus = outils.ouvrir(commande)
    erreurs = []
    for ligne in processus.stdout:
        ligne = ligne.strip()
        if _LIGNE_PROGRES.match(ligne):
            if duree and ligne.startswith("out_time_us="):
                try:
                    progression(min(0.99, int(ligne.split("=")[1]) / 1_000_000 / duree))
                except ValueError:
                    pass
        elif ligne:
            erreurs.append(ligne)
    if processus.wait() != 0:
        derniere = erreurs[-1] if erreurs else "erreur inconnue"
        raise ErreurConversion(_("FFmpeg n'a pas pu convertir ce fichier ({detail}).", detail=derniere[:160]))


# ---------------------------------------------------------------- documents (Pandoc)

def _pandoc(source: Path, sortie: Path, cible: str) -> None:
    pandoc = outils.trouver("pandoc")
    if not pandoc:
        raise ErreurConversion(_("Moteur de documents (Pandoc) introuvable."))
    lecteurs = {"txt": "markdown", "md": "markdown", "markdown": "markdown", "htm": "html",
                "tex": "latex"}
    ecrivains = {"txt": "plain", "md": "gfm", "tex": "latex"}
    ext = formats.extension(source)
    if cible == "pdf":
        _pandoc_pdf(pandoc, source, sortie, lecteurs.get(ext, ext))
        return
    commande = [pandoc, str(source), "-f", lecteurs.get(ext, ext), "-t", ecrivains.get(cible, cible),
                "-o", str(sortie)]
    if cible in ("html", "tex", "rtf", "epub"):
        commande.append("--standalone")
    if cible == "html":
        commande += ["--embed-resources", "--metadata", f"pagetitle={formats.nom_sans_extension(source)}"]
    resultat = outils.lancer(commande, cwd=str(source.parent))
    if resultat.returncode != 0:
        raise ErreurConversion(_("Pandoc n'a pas pu convertir ce document ({detail}).", detail=resultat.stderr.strip()[:160]))


def _pandoc_pdf(pandoc: str, source: Path, sortie: Path, lecteur: str) -> None:
    """Document -> PDF : Pandoc prépare la mise en page, Typst fabrique le PDF (pas besoin de LaTeX)."""
    typst = outils.trouver("typst")
    if not typst:
        raise ErreurConversion(_("Moteur PDF (Typst) introuvable."))
    with tempfile.TemporaryDirectory() as dossier:
        pdf = Path(dossier) / "document.pdf"
        resultat = outils.lancer([pandoc, str(source), "-f", lecteur, "-o", str(pdf),
                                  f"--pdf-engine={typst}", f"--extract-media={dossier}",
                                  "--metadata", f"title-meta={formats.nom_sans_extension(source)}"],
                                 cwd=str(source.parent))
        if resultat.returncode != 0 or not pdf.exists():
            raise ErreurConversion(_("Pandoc n'a pas pu convertir ce document ({detail}).",
                                     detail=resultat.stderr.strip()[:160]))
        shutil.move(str(pdf), sortie)


# ---------------------------------------------------------------- PDF (pypdfium2)

def _ouvrir_pdf(source: Path):
    try:
        import pypdfium2 as pdfium
    except ImportError as exc:
        raise ErreurConversion(_("Lecture des PDF indisponible (module pypdfium2 absent).")) from exc
    try:
        return pdfium.PdfDocument(str(source))
    except Exception as exc:
        raise ErreurConversion(_("Ce PDF est abîmé ou protégé par un mot de passe.")) from exc


def _pdf_en_texte(source: Path, sortie: Path) -> None:
    pdf = _ouvrir_pdf(source)
    try:
        pages = []
        for page in pdf:
            texte = page.get_textpage().get_text_range()
            pages.append(texte.replace("\r\n", "\n").strip())
        sortie.write_text("\n\n\f".join(pages) + "\n", encoding="utf-8")
    finally:
        pdf.close()


def _pdf_en_images(source: Path, dossier: Path, cible: str, options: Options,
                   progression: Progression) -> Path:
    """Une image par page. Une seule page : un fichier. Plusieurs : un dossier « nom (PDF) »."""
    pdf = _ouvrir_pdf(source)
    nom = formats.nom_sans_extension(source)
    try:
        nombre = len(pdf)
        if nombre == 0:
            raise ErreurConversion(_("Ce PDF ne contient aucune page."))
        if nombre == 1:
            sortie = chemin_libre(dossier, nom, cible)
            temporaire = sortie.with_name(sortie.name + ".partiel")
            _page_en_image(pdf[0], temporaire, cible, options)
            temporaire.replace(sortie)
            progression(1.0)
            return sortie
        final = dossier / f"{nom} (PDF)"
        n = 2
        while final.exists():
            final = dossier / f"{nom} (PDF) ({n})"
            n += 1
        temporaire = final.with_name(final.name + ".partiel")
        shutil.rmtree(temporaire, ignore_errors=True)
        temporaire.mkdir()
        try:
            chiffres = len(str(nombre))
            for i in range(nombre):
                _page_en_image(pdf[i], temporaire / f"{nom} - {str(i + 1).zfill(chiffres)}.{cible}",
                               cible, options)
                progression((i + 1) / nombre)
            temporaire.rename(final)
        except Exception:
            shutil.rmtree(temporaire, ignore_errors=True)
            raise
        return final
    except ErreurConversion:
        raise
    except Exception as exc:
        raise ErreurConversion(_("La conversion a échoué : {erreur}", erreur=exc)) from exc
    finally:
        pdf.close()


def _page_en_image(page, sortie: Path, cible: str, options: Options) -> None:
    largeur_pt = page.get_width()
    echelle = 150 / 72  # 150 points par pouce : net à l'écran et à l'impression
    if options.largeur_max and largeur_pt * echelle > options.largeur_max:
        echelle = options.largeur_max / largeur_pt
    image = page.render(scale=echelle).to_pil().convert("RGB")
    params = {"quality": options.qualite} if cible in ("jpg", "webp") else {"optimize": True}
    image.save(sortie, format={"jpg": "JPEG"}.get(cible, cible.upper()), **params)


# ---------------------------------------------------------------- données (CSV, TSV, JSON)

def _lire_tableau(source: Path) -> list[dict]:
    ext = formats.extension(source)
    texte = source.read_text(encoding="utf-8-sig")
    if ext == "json":
        donnees = json.loads(texte)
        if isinstance(donnees, dict):
            donnees = [donnees]
        if not isinstance(donnees, list) or not all(isinstance(l, dict) for l in donnees):
            raise ErreurConversion(_("Ce JSON n'est pas un tableau d'objets : impossible d'en faire un tableau."))
        return donnees
    separateur = "\t" if ext == "tsv" else None
    if separateur is None:
        try:
            separateur = csv.Sniffer().sniff(texte[:4096], delimiters=",;\t|").delimiter
        except csv.Error:
            separateur = ","
    return list(csv.DictReader(io.StringIO(texte), delimiter=separateur))


def _donnees(source: Path, sortie: Path, cible: str) -> None:
    lignes = _lire_tableau(source)
    if cible == "json":
        sortie.write_text(json.dumps(lignes, ensure_ascii=False, indent=2), encoding="utf-8")
        return
    colonnes: list[str] = []
    for ligne in lignes:
        for cle in ligne:
            if cle not in colonnes:
                colonnes.append(cle)
    with sortie.open("w", encoding="utf-8-sig", newline="") as f:
        ecrivain = csv.DictWriter(f, fieldnames=colonnes, delimiter="\t" if cible == "tsv" else ",")
        ecrivain.writeheader()
        for ligne in lignes:
            ecrivain.writerow({c: _texte(ligne.get(c, "")) for c in colonnes})


def _texte(valeur) -> str:
    if isinstance(valeur, (dict, list)):
        return json.dumps(valeur, ensure_ascii=False)
    return "" if valeur is None else str(valeur)


# ---------------------------------------------------------------- archives

def _extraire(source: Path, destination: Path) -> None:
    ext = formats.extension(source)
    if ext == "zip":
        with zipfile.ZipFile(source) as z:
            for membre in z.namelist():
                cible = (destination / membre).resolve()
                if not str(cible).startswith(str(destination.resolve())):
                    raise ErreurConversion(_("Archive suspecte (chemins hors du dossier) : refusée."))
            z.extractall(destination)
        return
    with tarfile.open(source) as t:
        t.extractall(destination, filter="data")


def _archive(source: Path, sortie: Path, cible: str) -> None:
    with tempfile.TemporaryDirectory() as dossier:
        contenu = Path(dossier) / "contenu"
        contenu.mkdir()
        _extraire(source, contenu)
        if cible == "zip":
            with zipfile.ZipFile(sortie, "w", zipfile.ZIP_DEFLATED) as z:
                for fichier in sorted(contenu.rglob("*")):
                    z.write(fichier, fichier.relative_to(contenu))
            return
        mode = {"tar": "w", "tar.gz": "w:gz", "tar.xz": "w:xz"}[cible]
        with tarfile.open(sortie, mode) as t:
            for element in sorted(contenu.iterdir()):
                t.add(element, arcname=element.name)


# ---------------------------------------------------------------- images -> un seul PDF

def assembler_pdf(sources: list[str | Path], base: Path | None = None, nom: str | None = None) -> Path:
    """Plusieurs images -> un seul PDF, dans l'ordre donné."""
    if not sources:
        raise ErreurConversion(_("Aucune image à assembler."))
    from PIL import ImageOps
    pages = [_aplatir(ImageOps.exif_transpose(_ouvrir_image(Path(s)))) for s in sources]
    dossier = dossier_sortie("Documents", base)
    sortie = chemin_libre(dossier, nom or _("Images assemblées"), "pdf")
    pages[0].save(sortie, format="PDF", save_all=True, append_images=pages[1:])
    return sortie
