"""Windows install: the file-copy part can be tested anywhere."""

import zipfile

import pytest

from mutatio import install
from mutatio.install import unpack, clean_converted_folder


def archive(tmp_path, content):
    path = tmp_path / "app.zip"
    with zipfile.ZipFile(path, "w") as z:
        for name, text in content.items():
            z.writestr(name, text)
    return path


def test_install_then_update(tmp_path):
    folder = tmp_path / "Programs" / "Mutatio"
    steps = []
    unpack(archive(tmp_path, {"Mutatio.exe": "v1", "_internal/tools/ffmpeg.exe": "x"}), folder, steps.append)
    assert (folder / "Mutatio.exe").read_text() == "v1" and steps[-1] == 1.0
    (folder / "ancien_fichier.txt").write_text("à retirer")
    unpack(archive(tmp_path, {"Mutatio.exe": "v2"}), folder)
    assert (folder / "Mutatio.exe").read_text() == "v2"
    assert not (folder / "ancien_fichier.txt").exists()
    assert sorted(p.name for p in folder.parent.iterdir()) == ["Mutatio"]  # neither .new nor .old


def test_malicious_archive_refused(tmp_path):
    folder = tmp_path / "Programs" / "Mutatio"
    with pytest.raises(ValueError):
        unpack(archive(tmp_path, {"../../evasion.txt": "non"}), folder)
    assert not folder.exists() and not (tmp_path / "evasion.txt").exists()


def test_empty_converted_folder_removed_without_asking(tmp_path):
    folder = tmp_path / "Mutatio"
    (folder / "Images").mkdir(parents=True)
    questions = []
    assert clean_converted_folder(folder, lambda d: questions.append(d) or False)
    assert questions == [] and not folder.exists()


def test_full_converted_folder_only_if_accepted(tmp_path):
    folder = tmp_path / "Mutatio"
    (folder / "Images").mkdir(parents=True)
    (folder / "Images" / "photo.webp").write_bytes(b"x")
    assert not clean_converted_folder(folder, lambda d: False)
    assert (folder / "Images" / "photo.webp").exists()
    assert clean_converted_folder(folder, lambda d: True)
    assert not folder.exists()


def test_shortcut_script_reads_the_variables_it_is_given(monkeypatch, tmp_path):
    """The PowerShell script must use the same environment variable names as the Python side."""
    import re
    seen = {}

    def fake_run(command, env, **kwargs):
        seen["script"], seen["env"] = command[-1], env

    monkeypatch.setattr(install.subprocess, "run", fake_run)
    install.create_shortcut(tmp_path / "Mutatio.lnk", tmp_path / "Mutatio.exe")
    used = set(re.findall(r"\$env:(\w+)", seen["script"]))
    assert used and used <= set(seen["env"]), used - set(seen["env"])
