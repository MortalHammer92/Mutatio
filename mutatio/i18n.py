"""Python-side translations: error messages and sub-folder names.

Source text is French: _("Phrase avec {variable}.", variable=...).
Translations of the interface itself live in web/translations.js.
"""

from __future__ import annotations

import locale
import os
import sys

LANGUAGES = {"fr": "Français", "en": "English", "es": "Español", "de": "Deutsch", "it": "Italiano"}
_current = "fr"

# Internal (English) key -> sub-folder name in each language
SUBFOLDERS = {
    "fr": {"Images": "Images", "Documents": "Documents", "Videos": "Vidéos", "Audio": "Audio", "Other": "Autres"},
    "en": {"Images": "Images", "Documents": "Documents", "Videos": "Videos", "Audio": "Audio", "Other": "Other"},
    "es": {"Images": "Imágenes", "Documents": "Documentos", "Videos": "Vídeos", "Audio": "Audio", "Other": "Otros"},
    "de": {"Images": "Bilder", "Documents": "Dokumente", "Videos": "Videos", "Audio": "Audio", "Other": "Andere"},
    "it": {"Images": "Immagini", "Documents": "Documenti", "Videos": "Video", "Audio": "Audio", "Other": "Altri"},
}

TRANSLATIONS = {
    "B": {"fr": "o", "es": "B", "de": "B", "it": "B"},
    "KB": {"fr": "Ko", "es": "KB", "de": "KB", "it": "KB"},
    "MB": {"fr": "Mo", "es": "MB", "de": "MB", "it": "MB"},
    "GB": {"fr": "Go", "es": "GB", "de": "GB", "it": "GB"},
    "The file is no longer at this location.": {
        "fr": "Le fichier n'existe plus à cet endroit.",
        "es": "El archivo ya no está en esta ubicación.",
        "de": "Die Datei befindet sich nicht mehr an diesem Ort.",
        "it": "Il file non si trova più in questa posizione."},
    ".{ext} files are not supported yet.": {
        "fr": "Format .{ext} pas encore pris en charge.",
        "es": "El formato .{ext} todavía no es compatible.",
        "de": "Das Format .{ext} wird noch nicht unterstützt.",
        "it": "Il formato .{ext} non è ancora supportato."},
    "This file can't be converted to {format}.": {
        "fr": "Impossible de convertir ce fichier en {format}.",
        "es": "No se puede convertir este archivo a {format}.",
        "de": "Diese Datei kann nicht in {format} umgewandelt werden.",
        "it": "Impossibile convertire questo file in {format}."},
    "Conversion failed: {error}": {
        "fr": "La conversion a échoué : {error}",
        "es": "La conversión ha fallado: {error}",
        "de": "Die Umwandlung ist fehlgeschlagen: {error}",
        "it": "La conversione non è riuscita: {error}"},
    "Unknown output format {format}.": {
        "fr": "Sortie {format} inconnue.",
        "es": "Formato de salida {format} desconocido.",
        "de": "Unbekanntes Ausgabeformat {format}.",
        "it": "Formato di uscita {format} sconosciuto."},
    "Audio/video engine (FFmpeg) not found.": {
        "fr": "Moteur audio/vidéo (FFmpeg) introuvable.",
        "es": "No se encuentra el motor de audio/vídeo (FFmpeg).",
        "de": "Audio-/Video-Engine (FFmpeg) nicht gefunden.",
        "it": "Motore audio/video (FFmpeg) non trovato."},
    "FFmpeg couldn't convert this file ({detail}).": {
        "fr": "FFmpeg n'a pas pu convertir ce fichier ({detail}).",
        "es": "FFmpeg no ha podido convertir este archivo ({detail}).",
        "de": "FFmpeg konnte diese Datei nicht umwandeln ({detail}).",
        "it": "FFmpeg non è riuscito a convertire questo file ({detail})."},
    "Document engine (Pandoc) not found.": {
        "fr": "Moteur de documents (Pandoc) introuvable.",
        "es": "No se encuentra el motor de documentos (Pandoc).",
        "de": "Dokument-Engine (Pandoc) nicht gefunden.",
        "it": "Motore dei documenti (Pandoc) non trovato."},
    "Pandoc couldn't convert this document ({detail}).": {
        "fr": "Pandoc n'a pas pu convertir ce document ({detail}).",
        "es": "Pandoc no ha podido convertir este documento ({detail}).",
        "de": "Pandoc konnte dieses Dokument nicht umwandeln ({detail}).",
        "it": "Pandoc non è riuscito a convertire questo documento ({detail})."},
    "Suspicious archive (paths outside the folder): refused.": {
        "fr": "Archive suspecte (chemins hors du dossier) : refusée.",
        "es": "Archivo comprimido sospechoso (rutas fuera de la carpeta): rechazado.",
        "de": "Verdächtiges Archiv (Pfade außerhalb des Ordners): abgelehnt.",
        "it": "Archivio sospetto (percorsi fuori dalla cartella): rifiutato."},
    "No images to combine.": {
        "fr": "Aucune image à assembler.",
        "es": "No hay imágenes que unir.",
        "de": "Keine Bilder zum Zusammenfügen.",
        "it": "Nessuna immagine da unire."},
    "Unexpected error: {error}": {
        "fr": "Erreur inattendue : {error}",
        "es": "Error inesperado: {error}",
        "de": "Unerwarteter Fehler: {error}",
        "it": "Errore imprevisto: {error}"},
    "Couldn't combine the images: {error}": {
        "fr": "Assemblage impossible : {error}",
        "es": "No se han podido unir las imágenes: {error}",
        "de": "Bilder konnten nicht zusammengefügt werden: {error}",
        "it": "Impossibile unire le immagini: {error}"},
    "Uninstall {name}?": {
        "fr": "Désinstaller {name} ?",
        "es": "¿Desinstalar {name}?",
        "de": "{name} deinstallieren?",
        "it": "Disinstallare {name}?"},
    "Also delete your converted files?\n\n{path}\n\nThey will be permanently deleted.": {
        "fr": "Supprimer aussi tes fichiers convertis ?\n\n{path}\n\nIls seront effacés définitivement.",
        "es": "¿Borrar también tus archivos convertidos?\n\n{path}\n\nSe eliminarán definitivamente.",
        "de": "Auch deine umgewandelten Dateien löschen?\n\n{path}\n\nSie werden endgültig gelöscht.",
        "it": "Eliminare anche i file convertiti?\n\n{path}\n\nVerranno cancellati definitivamente."},
    "{name} has been uninstalled.": {
        "fr": "{name} a été désinstallé.",
        "es": "{name} se ha desinstalado.",
        "de": "{name} wurde deinstalliert.",
        "it": "{name} è stato disinstallato."},
    "PDF engine (Typst) not found.": {
        "fr": "Moteur PDF (Typst) introuvable.",
        "es": "No se encuentra el motor PDF (Typst).",
        "de": "PDF-Engine (Typst) nicht gefunden.",
        "it": "Motore PDF (Typst) non trovato."},
    "This PDF is damaged or password-protected.": {
        "fr": "Ce PDF est abîmé ou protégé par un mot de passe.",
        "es": "Este PDF está dañado o protegido con contraseña.",
        "de": "Dieses PDF ist beschädigt oder passwortgeschützt.",
        "it": "Questo PDF è danneggiato o protetto da password."},
    "This PDF has no pages.": {
        "fr": "Ce PDF ne contient aucune page.",
        "es": "Este PDF no tiene páginas.",
        "de": "Dieses PDF hat keine Seiten.",
        "it": "Questo PDF non ha pagine."},
    "Combined images": {
        "fr": "Images assemblées",
        "es": "Imágenes unidas",
        "de": "Zusammengefügte Bilder",
        "it": "Immagini unite"},
    "{what}: unavailable ({module} module missing).": {
        "fr": "{what} indisponible (module {module} absent).",
        "es": "{what}: no disponible (falta el módulo {module}).",
        "de": "{what}: nicht verfügbar (Modul {module} fehlt).",
        "it": "{what}: non disponibile (modulo {module} mancante)."},
    "Reading HEIC photos": {
        "fr": "Lecture des photos HEIC",
        "es": "Lectura de fotos HEIC",
        "de": "Lesen von HEIC-Fotos",
        "it": "Lettura delle foto HEIC"},
    "Writing HEIC photos": {
        "fr": "Écriture des photos HEIC",
        "es": "Escritura de fotos HEIC",
        "de": "Schreiben von HEIC-Fotos",
        "it": "Scrittura delle foto HEIC"},
    "Reading SVG images": {
        "fr": "Lecture des images SVG",
        "es": "Lectura de imágenes SVG",
        "de": "Lesen von SVG-Bildern",
        "it": "Lettura delle immagini SVG"},
    "Reading RAW photos": {
        "fr": "Lecture des photos RAW",
        "es": "Lectura de fotos RAW",
        "de": "Lesen von RAW-Fotos",
        "it": "Lettura delle foto RAW"},
    "Reading PDFs": {
        "fr": "Lecture des PDF",
        "es": "Lectura de PDF",
        "de": "Lesen von PDFs",
        "it": "Lettura dei PDF"},
    "PDF to Word conversion": {
        "fr": "Conversion PDF vers Word",
        "es": "Conversión de PDF a Word",
        "de": "Umwandlung von PDF in Word",
        "it": "Conversione da PDF a Word"},
    "PDF to SVG conversion": {
        "fr": "Conversion PDF vers SVG",
        "es": "Conversión de PDF a SVG",
        "de": "Umwandlung von PDF in SVG",
        "it": "Conversione da PDF a SVG"},
    "This PDF can't be rebuilt as an editable document.": {
        "fr": "Impossible de reconstruire ce PDF en document modifiable.",
        "es": "No se puede reconstruir este PDF como documento editable.",
        "de": "Dieses PDF lässt sich nicht in ein bearbeitbares Dokument umwandeln.",
        "it": "Impossibile ricostruire questo PDF come documento modificabile."},
    "This video has no subtitles.": {
        "fr": "Cette vidéo ne contient pas de sous-titres.",
        "es": "Este vídeo no tiene subtítulos.",
        "de": "Dieses Video enthält keine Untertitel.",
        "it": "Questo video non contiene sottotitoli."},
    "These subtitles are pictures: no text can be extracted.": {
        "fr": "Ces sous-titres sont des images : impossible d'en tirer du texte.",
        "es": "Estos subtítulos son imágenes: no se puede extraer texto.",
        "de": "Diese Untertitel sind Bilder: Es lässt sich kein Text daraus gewinnen.",
        "it": "Questi sottotitoli sono immagini: impossibile ricavarne del testo."},
    "Reading YAML": {
        "fr": "Lecture du YAML",
        "es": "Lectura de YAML",
        "de": "Lesen von YAML",
        "it": "Lettura dello YAML"},
    "Writing YAML": {
        "fr": "Écriture du YAML",
        "es": "Escritura de YAML",
        "de": "Schreiben von YAML",
        "it": "Scrittura dello YAML"},
    "This {format} file is not a list of records: it can't be turned into a table.": {
        "fr": "Ce fichier {format} n'est pas un tableau d'objets : impossible d'en faire un tableau.",
        "es": "Este archivo {format} no es una lista de objetos: no se puede convertir en tabla.",
        "de": "Diese {format}-Datei ist keine Liste von Objekten: Daraus lässt sich keine Tabelle machen.",
        "it": "Questo file {format} non è un elenco di oggetti: impossibile ricavarne una tabella."},
    "Reading Excel files": {
        "fr": "Lecture des fichiers Excel",
        "es": "Lectura de archivos de Excel",
        "de": "Lesen von Excel-Dateien",
        "it": "Lettura dei file Excel"},
    "Writing Excel files": {
        "fr": "Écriture des fichiers Excel",
        "es": "Escritura de archivos de Excel",
        "de": "Schreiben von Excel-Dateien",
        "it": "Scrittura dei file Excel"},
    "Reading LibreOffice Calc files": {
        "fr": "Lecture des fichiers LibreOffice Calc",
        "es": "Lectura de archivos de LibreOffice Calc",
        "de": "Lesen von LibreOffice-Calc-Dateien",
        "it": "Lettura dei file di LibreOffice Calc"},
    "Writing LibreOffice Calc files": {
        "fr": "Écriture des fichiers LibreOffice Calc",
        "es": "Escritura de archivos de LibreOffice Calc",
        "de": "Schreiben von LibreOffice-Calc-Dateien",
        "it": "Scrittura dei file di LibreOffice Calc"},
    "Reading 7z archives": {
        "fr": "Lecture des archives 7z",
        "es": "Lectura de archivos 7z",
        "de": "Lesen von 7z-Archiven",
        "it": "Lettura degli archivi 7z"},
    "Creating 7z archives": {
        "fr": "Création des archives 7z",
        "es": "Creación de archivos 7z",
        "de": "Erstellen von 7z-Archiven",
        "it": "Creazione degli archivi 7z"},
    "Font conversion": {
        "fr": "Conversion des polices",
        "es": "Conversión de fuentes",
        "de": "Umwandlung von Schriftarten",
        "it": "Conversione dei font"},
    "Reading WOFF2 fonts": {
        "fr": "Lecture des polices WOFF2",
        "es": "Lectura de fuentes WOFF2",
        "de": "Lesen von WOFF2-Schriftarten",
        "it": "Lettura dei font WOFF2"},
    "Creating WOFF2 fonts": {
        "fr": "Création des polices WOFF2",
        "es": "Creación de fuentes WOFF2",
        "de": "Erstellen von WOFF2-Schriftarten",
        "it": "Creazione dei font WOFF2"},
    "This font is damaged or of an unknown type.": {
        "fr": "Cette police est abîmée ou d'un type inconnu.",
        "es": "Esta fuente está dañada o es de un tipo desconocido.",
        "de": "Diese Schriftart ist beschädigt oder unbekannt.",
        "it": "Questo font è danneggiato o di tipo sconosciuto."},
    "This font uses PostScript outlines: choose OTF instead of TTF.": {
        "fr": "Cette police est dessinée en courbes PostScript : choisis OTF plutôt que TTF.",
        "es": "Esta fuente usa contornos PostScript: elige OTF en lugar de TTF.",
        "de": "Diese Schriftart nutzt PostScript-Konturen: Wähle OTF statt TTF.",
        "it": "Questo font usa contorni PostScript: scegli OTF invece di TTF."},
}


def _(text: str, **variables) -> str:
    translated = text if _current == "en" else TRANSLATIONS.get(text, {}).get(_current, text)
    return translated.format(**variables) if variables else translated


def current() -> str:
    return _current


def choose(code: str | None) -> str:
    global _current
    _current = code if code in LANGUAGES else system_language()
    return _current


def folder_name(key: str) -> str:
    """"Videos" -> "Vidéos" in French, "Vídeos" in Spanish…"""
    return SUBFOLDERS[_current].get(key, key)


def system_language() -> str:
    """The computer's language if known, otherwise English."""
    code = ""
    if sys.platform == "win32":
        try:
            import ctypes
            primary = ctypes.windll.kernel32.GetUserDefaultUILanguage() & 0x3FF
            code = {0x0C: "fr", 0x09: "en", 0x0A: "es", 0x07: "de", 0x10: "it"}.get(primary, "")
        except Exception:
            code = ""
    if not code:
        for variable in ("LC_ALL", "LC_MESSAGES", "LANG"):
            if os.environ.get(variable):
                code = os.environ[variable][:2].lower()
                break
    if not code:
        try:
            code = (locale.getlocale()[0] or "")[:2].lower()
        except ValueError:
            code = ""
    return code if code in LANGUAGES else "en"
