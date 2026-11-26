"""The API called by the interface, tested without a window."""

import json
import time

from PIL import Image

from mutatio import APP_NAME
from mutatio.api import Api


def wait(api, limit=30):
    start = time.time()
    while api.state()["busy"] and time.time() - start < limit:
        time.sleep(0.05)
    return api.state()["files"]


def new_api(tmp_path):
    return Api(base=tmp_path / "Telechargements", config_folder=tmp_path / "config")


def image(tmp_path, name="photo.png"):
    path = tmp_path / name
    Image.new("RGB", (64, 48), "purple").save(path)
    return path


def test_info(tmp_path):
    info = new_api(tmp_path).info()
    assert info["name"] == APP_NAME and info["format_count"] > 70
    assert {f["id"] for f in info["families"]} >= {"image", "audio", "video", "document"}
    json.dumps(info)  # everything must be sendable to JavaScript


def test_full_queue(tmp_path):
    api = new_api(tmp_path)
    unknown = tmp_path / "plan.xyz"
    unknown.write_text("?")
    added = api.add([str(image(tmp_path)), str(unknown), str(tmp_path / "absent.png")])
    assert [f["status"] for f in added] == ["waiting", "unsupported"]
    assert added[0]["target"] == "webp" and added[0]["folder"] == "Images"
    assert api.add([str(tmp_path / "photo.png")]) == []  # no duplicate

    api.set_target("image", "jpg")
    assert api.convert({"quality": 70}) == 1
    files = wait(api)
    assert files[0]["status"] == "done" and files[0]["output"].endswith("photo.jpg")
    assert files[1]["status"] == "unsupported"
    json.dumps(files)


def test_whole_folder(tmp_path):
    folder = tmp_path / "vrac"
    (folder / "sous").mkdir(parents=True)
    image(folder, "a.png")
    image(folder / "sous", "b.png")
    assert len(new_api(tmp_path).add([str(folder)])) == 2


def test_error_does_not_stop_queue(tmp_path):
    api = new_api(tmp_path)
    damaged = tmp_path / "abime.png"
    damaged.write_bytes(b"rien")
    api.add([str(damaged), str(image(tmp_path))])
    api.convert()
    files = wait(api)
    assert [f["status"] for f in files] == ["error", "done"]
    assert files[0]["error"]


def test_failed_file_can_be_retried(tmp_path):
    api = new_api(tmp_path)
    source = tmp_path / "later.png"
    source.write_bytes(b"not yet an image")
    api.add([str(source)])
    api.convert()
    assert wait(api)[0]["status"] == "error"
    from PIL import Image
    Image.new("RGB", (10, 10)).save(source, format="PNG")  # the file is fixed: converting again works
    api.convert()
    assert wait(api)[0]["status"] == "done"


def test_settings_remembered(tmp_path):
    api = new_api(tmp_path)
    api.save_settings({"theme": "light", "quality": 90, "pirate": 1})
    api.set_target("audio", "flac")
    reread = new_api(tmp_path).read_settings()
    assert reread["theme"] == "light" and reread["quality"] == 90 and "pirate" not in reread
    assert reread["targets"]["audio"] == "flac"


def test_file_target_and_removal(tmp_path):
    api = new_api(tmp_path)
    f = api.add([str(image(tmp_path))])[0]
    assert api.set_file_target(f["id"], "pdf")["folder"] == "Documents"
    assert api.set_file_target(f["id"], "mp3")["target"] == "pdf"  # refused, unchanged
    assert api.remove(f["id"]) and api.state()["files"] == []


def test_combine_pdf(tmp_path):
    api = new_api(tmp_path)
    api.add([str(image(tmp_path, "p1.png")), str(image(tmp_path, "p2.png"))])
    result = api.combine_pdf()
    assert result["ok"] and result["output"].endswith(".pdf")


def test_all_button(tmp_path):
    api = new_api(tmp_path)
    sound = tmp_path / "note.csv"
    sound.write_text("a,b\n1,2\n", encoding="utf-8")
    api.add([str(image(tmp_path)), str(sound)])
    files = api.set_target_all("pdf")
    assert [f["target"] for f in files] == ["pdf", "xlsx"]  # a CSV cannot become a PDF: left unchanged


def test_open_folder_after_conversion(tmp_path):
    api = new_api(tmp_path)
    opened = []
    api._open = lambda folder: opened.append(folder) or True
    api.add([str(image(tmp_path, "a.png")), str(image(tmp_path, "b.png"))])
    api.convert({"auto_open": False})
    wait(api)
    assert opened == []
    assert api.open_results() and opened[-1].name == "Images"

    api.add([str(image(tmp_path, "c.png"))])
    api.set_target("image", "pdf")
    api.convert({"auto_open": True})
    wait(api)
    assert opened[-1].name == "Documents" and api.read_settings()["auto_open"] is True


def test_settings_from_version_1_are_kept(tmp_path):
    config = tmp_path / "cfg"
    config.mkdir()
    (config / "reglages.json").write_text(json.dumps({
        "theme": "clair", "langue": "fr", "taille_texte": 1.15, "qualite": 90, "largeur_max": 1920,
        "retirer_meta": False, "ouvrir_auto": True, "cibles": {"image": "png", "donnees": "xlsx"}}), encoding="utf-8")
    settings = Api(base=tmp_path / "dl", config_folder=config).read_settings()
    assert settings["theme"] == "light" and settings["language"] == "fr" and settings["text_size"] == 1.15
    assert settings["quality"] == 90 and settings["max_width"] == 1920 and settings["strip_metadata"] is False
    assert settings["auto_open"] is True and settings["targets"] == {"image": "png", "data": "xlsx"}


def test_readable_size():
    from mutatio.api import _readable_size
    assert _readable_size(500) == "500 o" and _readable_size(1536) == "1,5 Ko"  # tests run in French
