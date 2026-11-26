"""Catalogue des formats : ce qu'on sait lire, ce qu'on sait produire, et où ranger le résultat."""

from __future__ import annotations

from pathlib import Path

# Familles de fichiers (clé interne -> libellé affiché)
FAMILLES = {
    "image": "Images",
    "audio": "Audio",
    "video": "Vidéo",
    "document": "Documents",
    "pdf": "PDF",
    "donnees": "Données",
    "archive": "Archives",
    "soustitre": "Sous-titres",
}

# Sous-dossier de Téléchargements/<Appli>/ selon la famille du fichier PRODUIT
DOSSIER_PAR_FAMILLE = {
    "image": "Images",
    "audio": "Audio",
    "video": "Vidéos",
    "document": "Documents",
    "pdf": "Documents",
    "donnees": "Autres",
    "archive": "Autres",
    "soustitre": "Autres",
}

ENTREES = {
    "image": ["png", "jpg", "jpeg", "jfif", "webp", "gif", "bmp", "tif", "tiff", "ico",
              "avif", "heic", "heif", "tga", "ppm", "pgm", "pbm", "psd", "dds"],
    "audio": ["mp3", "wav", "flac", "ogg", "oga", "opus", "m4a", "aac", "wma", "aiff",
              "aif", "ac3", "amr", "mka", "caf", "mp2"],
    "video": ["mp4", "mov", "mkv", "avi", "webm", "wmv", "flv", "m4v", "mpg", "mpeg",
              "3gp", "ts", "mts", "m2ts", "ogv", "vob"],
    "document": ["md", "markdown", "txt", "html", "htm", "docx", "odt", "epub", "rtf",
                 "tex", "rst", "org", "ipynb", "textile"],
    "pdf": ["pdf"],
    "donnees": ["csv", "tsv", "json"],
    "archive": ["zip", "tar", "tar.gz", "tgz", "tar.bz2", "tbz2", "tar.xz", "txz"],
    "soustitre": ["srt", "vtt", "ass", "ssa"],
}

# Formats de sortie proposés pour chaque famille d'entrée (le premier = choix par défaut)
SORTIES = {
    "image": ["webp", "png", "jpg", "avif", "gif", "bmp", "tiff", "ico", "pdf"],
    "audio": ["mp3", "m4a", "flac", "wav", "ogg", "opus", "aiff"],
    "video": ["mp4", "webm", "mkv", "mov", "avi", "gif", "mp3", "m4a", "wav", "flac"],
    "document": ["docx", "pdf", "odt", "html", "md", "txt", "epub", "rtf", "tex", "rst"],
    "pdf": ["png", "jpg", "webp", "txt"],  # une image par page, ou le texte
    "donnees": ["json", "csv", "tsv"],
    "archive": ["zip", "tar.gz", "tar.xz", "tar"],
    "soustitre": ["srt", "vtt", "ass"],
}

# Famille d'un format PRODUIT (pour choisir le sous-dossier de rangement)
_FAMILLE_SORTIE = {
    "webp": "image", "png": "image", "jpg": "image", "avif": "image", "gif": "image",
    "bmp": "image", "tiff": "image", "ico": "image",
    "pdf": "document",
    "mp3": "audio", "m4a": "audio", "flac": "audio", "wav": "audio", "ogg": "audio",
    "opus": "audio", "aiff": "audio",
    "mp4": "video", "webm": "video", "mkv": "video", "mov": "video", "avi": "video",
    "docx": "document", "odt": "document", "html": "document", "md": "document",
    "txt": "document", "epub": "document", "rtf": "document", "tex": "document",
    "rst": "document",
    "json": "donnees", "csv": "donnees", "tsv": "donnees",
    "zip": "archive", "tar.gz": "archive", "tar.xz": "archive", "tar": "archive",
    "srt": "soustitre", "vtt": "soustitre", "ass": "soustitre",
}

_DOUBLES = ("tar.gz", "tar.bz2", "tar.xz")


def extension(chemin: str | Path) -> str:
    """Extension en minuscules, sans point. Gère les doubles extensions (.tar.gz)."""
    nom = Path(chemin).name.lower()
    for double in _DOUBLES:
        if nom.endswith("." + double):
            return double
    return Path(nom).suffix[1:]


def nom_sans_extension(chemin: str | Path) -> str:
    nom = Path(chemin).name
    ext = extension(chemin)
    return nom[: -(len(ext) + 1)] if ext else nom


def famille_entree(chemin: str | Path) -> str | None:
    ext = extension(chemin)
    for famille, exts in ENTREES.items():
        if ext in exts:
            return famille
    return None


def famille_sortie(format_cible: str) -> str:
    return _FAMILLE_SORTIE.get(format_cible, "donnees")


def dossier_rangement(format_cible: str) -> str:
    return DOSSIER_PAR_FAMILLE[famille_sortie(format_cible)]


def sorties_possibles(chemin: str | Path) -> list[str]:
    """Formats proposés pour ce fichier, sans son propre format (inutile de convertir PNG en PNG)."""
    famille = famille_entree(chemin)
    if famille is None:
        return []
    ext = extension(chemin)
    equivalents = {"jpeg": "jpg", "jfif": "jpg", "tif": "tiff", "htm": "html", "markdown": "md",
                   "aif": "aiff", "tgz": "tar.gz", "txz": "tar.xz"}
    ext = equivalents.get(ext, ext)
    return [f for f in SORTIES[famille] if f != ext]


def libelle(format_cible: str) -> str:
    speciaux = {"webp": "WebP", "opus": "Opus", "tar.gz": "TAR.GZ", "tar.xz": "TAR.XZ"}
    return speciaux.get(format_cible, format_cible.upper())


def nombre_de_formats() -> int:
    tous = {e for exts in ENTREES.values() for e in exts} | set(_FAMILLE_SORTIE)
    return len(tous)
