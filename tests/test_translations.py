"""No forgotten sentence: every text of the app exists in all 5 languages, with the same {variables}."""

import ast
import json
import re
from pathlib import Path

import pytest
from PIL import Image

from mutatio import APP_NAME, i18n
from mutatio.api import Api
from mutatio.engine import ConversionError, convert

ROOT = Path(__file__).resolve().parent.parent
PACKAGE = ROOT / "mutatio"
WEB = PACKAGE / "web"
OTHERS = ["fr", "es", "de", "it"]
PLACEHOLDER = re.compile(r"\{(\w+)\}")


def python_phrases():
    for file in PACKAGE.glob("*.py"):
        for node in ast.walk(ast.parse(file.read_text(encoding="utf-8"))):
            if (isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id == "_"
                    and node.args and isinstance(node.args[0], ast.Constant)):
                yield file.name, node.args[0].value


def js_translations():
    text = (WEB / "translations.js").read_text(encoding="utf-8").strip()
    return json.loads(text.removeprefix("window.TRANSLATIONS =").strip().rstrip(";"))


def web_phrases():
    html = (WEB / "index.html").read_text(encoding="utf-8")
    js = (WEB / "app.js").read_text(encoding="utf-8")
    phrases = set(re.findall(r'data-t(?:-aria|-title)?="([^"]+)"', html))
    phrases |= set(re.findall(r'\bt\(\s*"((?:[^"\\]|\\.)*)"', js))
    for a, b in re.findall(r'\btn\([^,]+,\s*"([^"]+)",\s*"([^"]+)"\)', js):
        phrases |= {a, b}
    for name in ("FAMILY_LABELS", "STATUSES", "HELP_TEXTS", "FAMILY_HELP_TEXTS"):
        block = re.search(rf"const {name} = \{{(.*?)\n?\}};", js, re.S).group(1)
        phrases |= set(re.findall(r':\s*"((?:[^"\\]|\\.)*)"', block))
    return phrases


def check(phrase, translations):
    assert phrase in translations, f"Traduction manquante : {phrase!r}"
    for code in OTHERS:
        translated = translations[phrase].get(code)
        assert translated, f"{code} manquant pour {phrase!r}"
        assert set(PLACEHOLDER.findall(translated)) == set(PLACEHOLDER.findall(phrase)), f"{code} : variables différentes dans {phrase!r}"


def test_python_messages_translated():
    phrases = list(python_phrases())
    assert len(phrases) >= 15
    for _file, phrase in phrases:
        check(phrase, i18n.TRANSLATIONS)


def test_interface_translated():
    translations = js_translations()
    phrases = web_phrases()
    assert len(phrases) >= 60
    for phrase in phrases:
        check(phrase, translations)


def test_subfolders_in_every_language():
    for code, names in i18n.SUBFOLDERS.items():
        assert set(names) == set(i18n.SUBFOLDERS["fr"]), code
        assert len(set(names.values())) == 5, code


@pytest.mark.parametrize("variable,expected", [("de_DE.UTF-8", "de"), ("it_IT", "it"), ("ja_JP", "en")])
def test_system_language(monkeypatch, variable, expected):
    monkeypatch.undo()  # remove the French forced by conftest
    monkeypatch.setattr("sys.platform", "linux")
    for v in ("LC_ALL", "LC_MESSAGES"):
        monkeypatch.delenv(v, raising=False)
    monkeypatch.setenv("LANG", variable)
    assert i18n.system_language() == expected


def test_app_in_english(tmp_path):
    api = Api(base=tmp_path / "dl", config_folder=tmp_path / "cfg")
    info = api.choose_language("en")
    assert info["language"] == "en" and "Videos" in info["subfolders"] and "Other" in info["subfolders"]
    assert Api(base=tmp_path / "dl", config_folder=tmp_path / "cfg").read_settings()["language"] == "en"

    photo = tmp_path / "photo.png"
    Image.new("RGB", (20, 20), "teal").save(photo)
    assert convert(photo, "pdf", base=tmp_path / "dl").parent == tmp_path / "dl" / APP_NAME / "Documents"
    i18n.choose("es")
    assert convert(photo, "png", base=tmp_path / "dl").parent.name == "Imágenes"
    fake = tmp_path / "plan.xyz"
    fake.write_text("?")
    with pytest.raises(ConversionError, match="todavía no es compatible"):
        convert(fake, "png", base=tmp_path / "dl")


def test_installer_page_translated():
    page = ROOT / "installer" / "page"
    text = (page / "translations.js").read_text(encoding="utf-8").strip()
    translations = json.loads(text.removeprefix("window.TRANSLATIONS =").strip().rstrip(";"))
    html = (page / "install.html").read_text(encoding="utf-8")
    phrases = set(re.findall(r'data-t="([^"]+)"', html)) | set(re.findall(r'\bt\(\s*"((?:[^"\\]|\\.)*)"', html))
    assert len(phrases) >= 15
    for phrase in phrases:
        check(phrase, translations)
