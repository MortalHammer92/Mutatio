"""Traductions côté Python : messages d'erreur et noms des sous-dossiers.

Le texte source est en français : _("Phrase avec {variable}.", variable=...).
Les traductions de l'interface elle-même sont dans web/langues.js.
"""

from __future__ import annotations

import locale
import os
import sys

LANGUES = {"fr": "Français", "en": "English", "es": "Español", "de": "Deutsch", "it": "Italiano"}
_courante = "fr"

# Clé interne (française) -> nom du sous-dossier dans chaque langue
SOUS_DOSSIERS = {
    "fr": {"Images": "Images", "Documents": "Documents", "Vidéos": "Vidéos", "Audio": "Audio", "Autres": "Autres"},
    "en": {"Images": "Images", "Documents": "Documents", "Vidéos": "Videos", "Audio": "Audio", "Autres": "Other"},
    "es": {"Images": "Imágenes", "Documents": "Documentos", "Vidéos": "Vídeos", "Audio": "Audio", "Autres": "Otros"},
    "de": {"Images": "Bilder", "Documents": "Dokumente", "Vidéos": "Videos", "Audio": "Audio", "Autres": "Andere"},
    "it": {"Images": "Immagini", "Documents": "Documenti", "Vidéos": "Video", "Audio": "Audio", "Autres": "Altri"},
}

TRADUCTIONS = {
    "Le fichier n'existe plus à cet endroit.": {
        "en": "The file is no longer at this location.",
        "es": "El archivo ya no está en esta ubicación.",
        "de": "Die Datei befindet sich nicht mehr an diesem Ort.",
        "it": "Il file non si trova più in questa posizione."},
    "Format .{ext} pas encore pris en charge.": {
        "en": ".{ext} files are not supported yet.",
        "es": "El formato .{ext} todavía no es compatible.",
        "de": "Das Format .{ext} wird noch nicht unterstützt.",
        "it": "Il formato .{ext} non è ancora supportato."},
    "Impossible de convertir ce fichier en {format}.": {
        "en": "This file can't be converted to {format}.",
        "es": "No se puede convertir este archivo a {format}.",
        "de": "Diese Datei kann nicht in {format} umgewandelt werden.",
        "it": "Impossibile convertire questo file in {format}."},
    "La conversion a échoué : {erreur}": {
        "en": "Conversion failed: {erreur}",
        "es": "La conversión ha fallado: {erreur}",
        "de": "Die Umwandlung ist fehlgeschlagen: {erreur}",
        "it": "La conversione non è riuscita: {erreur}"},
    "Lecture des photos HEIC indisponible (module pillow-heif absent).": {
        "en": "HEIC photos can't be read (pillow-heif module missing).",
        "es": "No se pueden leer fotos HEIC (falta el módulo pillow-heif).",
        "de": "HEIC-Fotos können nicht gelesen werden (Modul pillow-heif fehlt).",
        "it": "Impossibile leggere le foto HEIC (modulo pillow-heif mancante)."},
    "Sortie {format} inconnue.": {
        "en": "Unknown output format {format}.",
        "es": "Formato de salida {format} desconocido.",
        "de": "Unbekanntes Ausgabeformat {format}.",
        "it": "Formato di uscita {format} sconosciuto."},
    "Moteur audio/vidéo (FFmpeg) introuvable.": {
        "en": "Audio/video engine (FFmpeg) not found.",
        "es": "No se encuentra el motor de audio/vídeo (FFmpeg).",
        "de": "Audio-/Video-Engine (FFmpeg) nicht gefunden.",
        "it": "Motore audio/video (FFmpeg) non trovato."},
    "FFmpeg n'a pas pu convertir ce fichier ({detail}).": {
        "en": "FFmpeg couldn't convert this file ({detail}).",
        "es": "FFmpeg no ha podido convertir este archivo ({detail}).",
        "de": "FFmpeg konnte diese Datei nicht umwandeln ({detail}).",
        "it": "FFmpeg non è riuscito a convertire questo file ({detail})."},
    "Moteur de documents (Pandoc) introuvable.": {
        "en": "Document engine (Pandoc) not found.",
        "es": "No se encuentra el motor de documentos (Pandoc).",
        "de": "Dokument-Engine (Pandoc) nicht gefunden.",
        "it": "Motore dei documenti (Pandoc) non trovato."},
    "Pandoc n'a pas pu convertir ce document ({detail}).": {
        "en": "Pandoc couldn't convert this document ({detail}).",
        "es": "Pandoc no ha podido convertir este documento ({detail}).",
        "de": "Pandoc konnte dieses Dokument nicht umwandeln ({detail}).",
        "it": "Pandoc non è riuscito a convertire questo documento ({detail})."},
    "Ce JSON n'est pas un tableau d'objets : impossible d'en faire un tableau.": {
        "en": "This JSON is not a list of objects, so it can't become a table.",
        "es": "Este JSON no es una lista de objetos: no se puede convertir en tabla.",
        "de": "Dieses JSON ist keine Liste von Objekten und kann keine Tabelle werden.",
        "it": "Questo JSON non è un elenco di oggetti: non può diventare una tabella."},
    "Archive suspecte (chemins hors du dossier) : refusée.": {
        "en": "Suspicious archive (paths outside the folder): refused.",
        "es": "Archivo comprimido sospechoso (rutas fuera de la carpeta): rechazado.",
        "de": "Verdächtiges Archiv (Pfade außerhalb des Ordners): abgelehnt.",
        "it": "Archivio sospetto (percorsi fuori dalla cartella): rifiutato."},
    "Aucune image à assembler.": {
        "en": "No images to combine.",
        "es": "No hay imágenes que unir.",
        "de": "Keine Bilder zum Zusammenfügen.",
        "it": "Nessuna immagine da unire."},
    "Erreur inattendue : {erreur}": {
        "en": "Unexpected error: {erreur}",
        "es": "Error inesperado: {erreur}",
        "de": "Unerwarteter Fehler: {erreur}",
        "it": "Errore imprevisto: {erreur}"},
    "Assemblage impossible : {erreur}": {
        "en": "Couldn't combine the images: {erreur}",
        "es": "No se han podido unir las imágenes: {erreur}",
        "de": "Bilder konnten nicht zusammengefügt werden: {erreur}",
        "it": "Impossibile unire le immagini: {erreur}"},
    "Désinstaller {nom} ?": {
        "en": "Uninstall {nom}?",
        "es": "¿Desinstalar {nom}?",
        "de": "{nom} deinstallieren?",
        "it": "Disinstallare {nom}?"},
    "Supprimer aussi tes fichiers convertis ?\n\n{chemin}\n\nIls seront effacés définitivement.": {
        "en": "Also delete your converted files?\n\n{chemin}\n\nThey will be permanently deleted.",
        "es": "¿Borrar también tus archivos convertidos?\n\n{chemin}\n\nSe eliminarán definitivamente.",
        "de": "Auch deine umgewandelten Dateien löschen?\n\n{chemin}\n\nSie werden endgültig gelöscht.",
        "it": "Eliminare anche i file convertiti?\n\n{chemin}\n\nVerranno cancellati definitivamente."},
    "{nom} a été désinstallé.": {
        "en": "{nom} has been uninstalled.",
        "es": "{nom} se ha desinstalado.",
        "de": "{nom} wurde deinstalliert.",
        "it": "{nom} è stato disinstallato."},
    "Moteur PDF (Typst) introuvable.": {
        "en": "PDF engine (Typst) not found.",
        "es": "No se encuentra el motor PDF (Typst).",
        "de": "PDF-Engine (Typst) nicht gefunden.",
        "it": "Motore PDF (Typst) non trovato."},
    "Lecture des PDF indisponible (module pypdfium2 absent).": {
        "en": "PDF files can't be read (pypdfium2 module missing).",
        "es": "No se pueden leer PDF (falta el módulo pypdfium2).",
        "de": "PDF-Dateien können nicht gelesen werden (Modul pypdfium2 fehlt).",
        "it": "Impossibile leggere i PDF (modulo pypdfium2 mancante)."},
    "Ce PDF est abîmé ou protégé par un mot de passe.": {
        "en": "This PDF is damaged or password-protected.",
        "es": "Este PDF está dañado o protegido con contraseña.",
        "de": "Dieses PDF ist beschädigt oder passwortgeschützt.",
        "it": "Questo PDF è danneggiato o protetto da password."},
    "Ce PDF ne contient aucune page.": {
        "en": "This PDF has no pages.",
        "es": "Este PDF no tiene páginas.",
        "de": "Dieses PDF hat keine Seiten.",
        "it": "Questo PDF non ha pagine."},
    "Images assemblées": {
        "en": "Combined images",
        "es": "Imágenes unidas",
        "de": "Zusammengefügte Bilder",
        "it": "Immagini unite"},
}


def _(texte: str, **variables) -> str:
    traduit = texte if _courante == "fr" else TRADUCTIONS.get(texte, {}).get(_courante, texte)
    return traduit.format(**variables) if variables else traduit


def courante() -> str:
    return _courante


def choisir(code: str | None) -> str:
    global _courante
    _courante = code if code in LANGUES else langue_systeme()
    return _courante


def nom_dossier(cle: str) -> str:
    """"Vidéos" -> "Videos" en anglais, "Vídeos" en espagnol…"""
    return SOUS_DOSSIERS[_courante].get(cle, cle)


def langue_systeme() -> str:
    """Langue de l'ordinateur si on la connaît, sinon l'anglais."""
    code = ""
    if sys.platform == "win32":
        try:
            import ctypes
            primaire = ctypes.windll.kernel32.GetUserDefaultUILanguage() & 0x3FF
            code = {0x0C: "fr", 0x09: "en", 0x0A: "es", 0x07: "de", 0x10: "it"}.get(primaire, "")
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
    return code if code in LANGUES else "en"
