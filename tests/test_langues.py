"""Aucune phrase oubliée : chaque texte de l'appli existe dans les 5 langues, avec les mêmes {variables}."""

import ast
import json
import re
from pathlib import Path

import pytest
from PIL import Image

from mutatio import NOM_APPLI, langues
from mutatio.api import Api
from mutatio.moteur import ErreurConversion, convertir

RACINE = Path(__file__).resolve().parent.parent
PAQUET = RACINE / "mutatio"
WEB = PAQUET / "web"
AUTRES = ["en", "es", "de", "it"]
VARIABLE = re.compile(r"\{(\w+)\}")


def phrases_python():
    for fichier in PAQUET.glob("*.py"):
        for noeud in ast.walk(ast.parse(fichier.read_text(encoding="utf-8"))):
            if (isinstance(noeud, ast.Call) and isinstance(noeud.func, ast.Name) and noeud.func.id == "_"
                    and noeud.args and isinstance(noeud.args[0], ast.Constant)):
                yield fichier.name, noeud.args[0].value


def traductions_js():
    texte = (WEB / "langues.js").read_text(encoding="utf-8").strip()
    return json.loads(texte.removeprefix("window.TRADUCTIONS =").strip().rstrip(";"))


def phrases_web():
    html = (WEB / "index.html").read_text(encoding="utf-8")
    js = (WEB / "app.js").read_text(encoding="utf-8")
    phrases = set(re.findall(r'data-t(?:-aria|-title)?="([^"]+)"', html))
    phrases |= set(re.findall(r'\bt\(\s*"((?:[^"\\]|\\.)*)"', js))
    for a, b in re.findall(r'\btn\([^,]+,\s*"([^"]+)",\s*"([^"]+)"\)', js):
        phrases |= {a, b}
    for nom in ("LIBELLES_FAMILLES", "STATUTS", "AIDES"):
        bloc = re.search(rf"const {nom} = \{{(.*?)\}};", js, re.S).group(1)
        phrases |= set(re.findall(r':\s*"((?:[^"\\]|\\.)*)"', bloc))
    return phrases


def verifier(phrase, traductions):
    assert phrase in traductions, f"Traduction manquante : {phrase!r}"
    for code in AUTRES:
        traduit = traductions[phrase].get(code)
        assert traduit, f"{code} manquant pour {phrase!r}"
        assert set(VARIABLE.findall(traduit)) == set(VARIABLE.findall(phrase)), f"{code} : variables différentes dans {phrase!r}"


def test_messages_python_traduits():
    phrases = list(phrases_python())
    assert len(phrases) >= 15
    for _fichier, phrase in phrases:
        verifier(phrase, langues.TRADUCTIONS)


def test_interface_traduite():
    traductions = traductions_js()
    phrases = phrases_web()
    assert len(phrases) >= 60
    for phrase in phrases:
        verifier(phrase, traductions)


def test_sous_dossiers_dans_chaque_langue():
    for code, noms in langues.SOUS_DOSSIERS.items():
        assert set(noms) == set(langues.SOUS_DOSSIERS["fr"]), code
        assert len(set(noms.values())) == 5, code


@pytest.mark.parametrize("variable,attendu", [("de_DE.UTF-8", "de"), ("it_IT", "it"), ("ja_JP", "en")])
def test_langue_du_systeme(monkeypatch, variable, attendu):
    monkeypatch.undo()  # retire le français forcé par conftest
    monkeypatch.setattr("sys.platform", "linux")
    for v in ("LC_ALL", "LC_MESSAGES"):
        monkeypatch.delenv(v, raising=False)
    monkeypatch.setenv("LANG", variable)
    assert langues.langue_systeme() == attendu


def test_appli_en_anglais(tmp_path):
    api = Api(base=tmp_path / "dl", dossier_config=tmp_path / "cfg")
    infos = api.choisir_langue("en")
    assert infos["langue"] == "en" and "Videos" in infos["sous_dossiers"] and "Other" in infos["sous_dossiers"]
    assert Api(base=tmp_path / "dl", dossier_config=tmp_path / "cfg").lire_reglages()["langue"] == "en"

    photo = tmp_path / "photo.png"
    Image.new("RGB", (20, 20), "teal").save(photo)
    assert convertir(photo, "pdf", base=tmp_path / "dl").parent == tmp_path / "dl" / NOM_APPLI / "Documents"
    langues.choisir("es")
    assert convertir(photo, "png", base=tmp_path / "dl").parent.name == "Imágenes"
    faux = tmp_path / "plan.xyz"
    faux.write_text("?")
    with pytest.raises(ErreurConversion, match="todavía no es compatible"):
        convertir(faux, "png", base=tmp_path / "dl")


def test_page_installeur_traduite():
    page = RACINE / "installeur" / "page"
    texte = (page / "langues.js").read_text(encoding="utf-8").strip()
    traductions = json.loads(texte.removeprefix("window.TRADUCTIONS =").strip().rstrip(";"))
    html = (page / "installation.html").read_text(encoding="utf-8")
    phrases = set(re.findall(r'data-t="([^"]+)"', html)) | set(re.findall(r'\bt\(\s*"((?:[^"\\]|\\.)*)"', html))
    assert len(phrases) >= 15
    for phrase in phrases:
        verifier(phrase, traductions)
