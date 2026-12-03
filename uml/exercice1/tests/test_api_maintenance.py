import pytest
from fastapi.testclient import TestClient

from api.application import creer_application
from api.conteneur import Conteneur

PAUL = {"X-Identifiant-Technicien": "T001"}
AWA = {"X-Identifiant-Usager": "U001"}


@pytest.fixture
def client():
    client = TestClient(creer_application(Conteneur.en_memoire()))
    client.post("/administration/forfaits",
                json={"libelle": "Classique", "duree_incluse_min": 30, "tarif_minute_supp": 0.05})
    client.post("/administration/stations",
                json={"nom": "Gare", "adresse": "1 place de la Gare", "nb_bornes": 3})
    for numero, borne in (("V001", 1), ("V002", 2)):
        client.post("/administration/stations/Gare/velos",
                    json={"numero": numero, "numero_borne": borne})
    client.post("/administration/techniciens",
                json={"identifiant": "T001", "nom": "Martin", "prenom": "Paul",
                      "matricule": "M42"})
    client.post("/usagers", json={"identifiant": "U001", "nom": "Diallo", "prenom": "Awa",
                                  "email": "awa@exemple.fr", "libelle_forfait": "Classique"})
    return client


def test_consulter_etat(client):
    reponse = client.get("/maintenance/velos", headers=PAUL)
    assert reponse.status_code == 200
    assert reponse.json() == [
        {"station": "Gare", "numero_borne": 1, "numero_velo": "V001", "etat": "DISPONIBLE"},
        {"station": "Gare", "numero_borne": 2, "numero_velo": "V002", "etat": "DISPONIBLE"},
    ]


def test_marquer_hors_service(client):
    reponse = client.post("/maintenance/velos/V002/signalements",
                          json={"motif": "frein arrière défectueux"}, headers=PAUL)
    assert reponse.status_code == 201
    assert reponse.json() == {"numero_velo": "V002", "motif": "frein arrière défectueux",
                              "etat": "HORS_SERVICE"}

    assert client.get("/maintenance/velos/hors-service", headers=PAUL).json() == {
        "velos": ["V002"]}
    disponibilite = client.get("/stations/Gare/disponibilite", headers=AWA).json()
    assert disponibilite["velos_disponibles"] == 1


def test_deux_fois_hors_service(client):
    client.post("/maintenance/velos/V002/signalements", json={"motif": "frein"}, headers=PAUL)
    reponse = client.post("/maintenance/velos/V002/signalements",
                          json={"motif": "frein"}, headers=PAUL)
    assert reponse.status_code == 409
    assert reponse.json()["detail"] == "Transition interdite : HORS_SERVICE -> HORS_SERVICE"


def test_velo_en_course(client):
    client.post("/courses", json={"numero_velo": "V001"}, headers=AWA)
    reponse = client.post("/maintenance/velos/V001/signalements",
                          json={"motif": "bruit"}, headers=PAUL)
    assert reponse.status_code == 409
    assert reponse.json()["code"] == "REGLE_METIER"


def test_velo_inconnu(client):
    reponse = client.post("/maintenance/velos/V999/signalements",
                          json={"motif": "?"}, headers=PAUL)
    assert reponse.status_code == 404


def test_un_usager_n_est_pas_un_technicien(client):
    reponse = client.get("/maintenance/velos", headers={"X-Identifiant-Technicien": "U001"})
    assert reponse.status_code == 404
    assert reponse.json()["detail"] == "Technicien inconnu : U001"


def test_motif_obligatoire(client):
    reponse = client.post("/maintenance/velos/V002/signalements", json={"motif": ""},
                          headers=PAUL)
    assert reponse.status_code == 422