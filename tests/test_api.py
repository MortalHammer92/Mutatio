"""L'API appelée par l'interface, testée sans fenêtre."""

import json
import time

from PIL import Image

from mutatio import NOM_APPLI
from mutatio.api import Api


def attendre(api, limite=30):
    debut = time.time()
    while api.etat()["occupe"] and time.time() - debut < limite:
        time.sleep(0.05)
    return api.etat()["fichiers"]


def nouvelle_api(tmp_path):
    return Api(base=tmp_path / "Telechargements", dossier_config=tmp_path / "config")


def image(tmp_path, nom="photo.png"):
    chemin = tmp_path / nom
    Image.new("RGB", (64, 48), "purple").save(chemin)
    return chemin


def test_infos(tmp_path):
    infos = nouvelle_api(tmp_path).infos()
    assert infos["nom"] == NOM_APPLI and infos["nb_formats"] > 70
    assert {f["id"] for f in infos["familles"]} >= {"image", "audio", "video", "document"}
    json.dumps(infos)  # tout doit passer vers JavaScript


def test_file_complete(tmp_path):
    api = nouvelle_api(tmp_path)
    inconnu = tmp_path / "plan.xyz"
    inconnu.write_text("?")
    ajoutes = api.ajouter([str(image(tmp_path)), str(inconnu), str(tmp_path / "absent.png")])
    assert [f["statut"] for f in ajoutes] == ["attente", "non_pris"]
    assert ajoutes[0]["cible"] == "webp" and ajoutes[0]["dossier"] == "Images"
    assert api.ajouter([str(tmp_path / "photo.png")]) == []  # pas de doublon

    api.definir_cible("image", "jpg")
    assert api.convertir({"qualite": 70}) == 1
    fichiers = attendre(api)
    assert fichiers[0]["statut"] == "termine" and fichiers[0]["sortie"].endswith("photo.jpg")
    assert fichiers[1]["statut"] == "non_pris"
    json.dumps(fichiers)


def test_un_dossier_entier(tmp_path):
    dossier = tmp_path / "vrac"
    (dossier / "sous").mkdir(parents=True)
    image(dossier, "a.png")
    image(dossier / "sous", "b.png")
    assert len(nouvelle_api(tmp_path).ajouter([str(dossier)])) == 2


def test_erreur_n_arrete_pas_la_file(tmp_path):
    api = nouvelle_api(tmp_path)
    abime = tmp_path / "abime.png"
    abime.write_bytes(b"rien")
    api.ajouter([str(abime), str(image(tmp_path))])
    api.convertir()
    fichiers = attendre(api)
    assert [f["statut"] for f in fichiers] == ["erreur", "termine"]
    assert fichiers[0]["erreur"]


def test_reglages_memorises(tmp_path):
    api = nouvelle_api(tmp_path)
    api.sauver_reglages({"theme": "clair", "qualite": 90, "pirate": 1})
    api.definir_cible("audio", "flac")
    relu = nouvelle_api(tmp_path).lire_reglages()
    assert relu["theme"] == "clair" and relu["qualite"] == 90 and "pirate" not in relu
    assert relu["cibles"]["audio"] == "flac"


def test_cible_fichier_et_retrait(tmp_path):
    api = nouvelle_api(tmp_path)
    f = api.ajouter([str(image(tmp_path))])[0]
    assert api.definir_cible_fichier(f["id"], "pdf")["dossier"] == "Documents"
    assert api.definir_cible_fichier(f["id"], "mp3")["cible"] == "pdf"  # refusé, inchangé
    assert api.retirer(f["id"]) and api.etat()["fichiers"] == []


def test_assembler_pdf(tmp_path):
    api = nouvelle_api(tmp_path)
    api.ajouter([str(image(tmp_path, "p1.png")), str(image(tmp_path, "p2.png"))])
    resultat = api.assembler_pdf()
    assert resultat["ok"] and resultat["sortie"].endswith(".pdf")


def test_bouton_tous(tmp_path):
    api = nouvelle_api(tmp_path)
    son = tmp_path / "note.csv"
    son.write_text("a,b\n1,2\n", encoding="utf-8")
    api.ajouter([str(image(tmp_path)), str(son)])
    fichiers = api.definir_cible_tous("pdf")
    assert [f["cible"] for f in fichiers] == ["pdf", "json"]  # le CSV ne peut pas devenir PDF : inchangé


def test_ouvrir_dossier_apres_conversion(tmp_path):
    api = nouvelle_api(tmp_path)
    ouverts = []
    api._ouvrir = lambda dossier: ouverts.append(dossier) or True
    api.ajouter([str(image(tmp_path, "a.png")), str(image(tmp_path, "b.png"))])
    api.convertir({"ouvrir_auto": False})
    attendre(api)
    assert ouverts == []
    assert api.ouvrir_resultats() and ouverts[-1].name == "Images"

    api.ajouter([str(image(tmp_path, "c.png"))])
    api.definir_cible("image", "pdf")
    api.convertir({"ouvrir_auto": True})
    attendre(api)
    assert ouverts[-1].name == "Documents" and api.lire_reglages()["ouvrir_auto"] is True
