"""Installation Windows : la partie copie de fichiers se teste partout."""

import zipfile

import pytest

from mutatio.installation import decompresser, nettoyer_dossier_converti


def archive(tmp_path, contenu):
    chemin = tmp_path / "app.zip"
    with zipfile.ZipFile(chemin, "w") as z:
        for nom, texte in contenu.items():
            z.writestr(nom, texte)
    return chemin


def test_installe_puis_met_a_jour(tmp_path):
    dossier = tmp_path / "Programs" / "Mutatio"
    etapes = []
    decompresser(archive(tmp_path, {"Mutatio.exe": "v1", "_internal/outils/ffmpeg.exe": "x"}), dossier, etapes.append)
    assert (dossier / "Mutatio.exe").read_text() == "v1" and etapes[-1] == 1.0
    (dossier / "ancien_fichier.txt").write_text("à retirer")
    decompresser(archive(tmp_path, {"Mutatio.exe": "v2"}), dossier)
    assert (dossier / "Mutatio.exe").read_text() == "v2"
    assert not (dossier / "ancien_fichier.txt").exists()
    assert sorted(p.name for p in dossier.parent.iterdir()) == ["Mutatio"]  # ni .nouveau ni .ancien


def test_archive_piegee_refusee(tmp_path):
    dossier = tmp_path / "Programs" / "Mutatio"
    with pytest.raises(ValueError):
        decompresser(archive(tmp_path, {"../../evasion.txt": "non"}), dossier)
    assert not dossier.exists() and not (tmp_path / "evasion.txt").exists()


def test_dossier_converti_vide_supprime_sans_question(tmp_path):
    dossier = tmp_path / "Mutatio"
    (dossier / "Images").mkdir(parents=True)
    questions = []
    assert nettoyer_dossier_converti(dossier, lambda d: questions.append(d) or False)
    assert questions == [] and not dossier.exists()


def test_dossier_converti_plein_seulement_si_accepte(tmp_path):
    dossier = tmp_path / "Mutatio"
    (dossier / "Images").mkdir(parents=True)
    (dossier / "Images" / "photo.webp").write_bytes(b"x")
    assert not nettoyer_dossier_converti(dossier, lambda d: False)
    assert (dossier / "Images" / "photo.webp").exists()
    assert nettoyer_dossier_converti(dossier, lambda d: True)
    assert not dossier.exists()
