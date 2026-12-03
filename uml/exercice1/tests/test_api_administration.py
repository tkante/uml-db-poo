import pytest
from fastapi.testclient import TestClient

from api.application import creer_application
from api.conteneur import Conteneur


@pytest.fixture
def client():
    return TestClient(creer_application(Conteneur.en_memoire()))


@pytest.fixture
def client_avec_station(client):
    client.post("/administration/stations",
                json={"nom": "Gare", "adresse": "1 place de la Gare", "nb_bornes": 3})
    return client


def test_creer_un_forfait(client):
    reponse = client.post("/administration/forfaits",
                          json={"libelle": "Classique", "duree_incluse_min": 30,
                                "tarif_minute_supp": 0.05})
    assert reponse.status_code == 201
    assert reponse.json()["libelle"] == "Classique"


def test_forfait_en_double(client):
    forfait = {"libelle": "Classique", "duree_incluse_min": 30, "tarif_minute_supp": 0.05}
    client.post("/administration/forfaits", json=forfait)
    reponse = client.post("/administration/forfaits", json=forfait)
    assert reponse.status_code == 409
    assert reponse.json() == {"code": "CONFLIT", "detail": "Le forfait Classique existe déjà."}


def test_ajouter_un_velo(client_avec_station):
    reponse = client_avec_station.post("/administration/stations/Gare/velos",
                                       json={"numero": "V001", "numero_borne": 1})
    assert reponse.status_code == 201
    assert reponse.json() == {"numero": "V001", "numero_borne": 1}


def test_borne_occupee(client_avec_station):
    client_avec_station.post("/administration/stations/Gare/velos",
                             json={"numero": "V001", "numero_borne": 1})
    reponse = client_avec_station.post("/administration/stations/Gare/velos",
                                       json={"numero": "V002", "numero_borne": 1})
    assert reponse.status_code == 409
    assert reponse.json()["detail"] == "La borne 1 est occupée ou hors service."


def test_station_inconnue(client):
    reponse = client.post("/administration/stations/Nulle-part/velos",
                          json={"numero": "V001", "numero_borne": 1})
    assert reponse.status_code == 404
    assert reponse.json()["code"] == "RESSOURCE_INTROUVABLE"


def test_donnees_invalides(client):
    reponse = client.post("/administration/techniciens",
                          json={"identifiant": "T001", "nom": "Martin", "prenom": "Paul"})
    assert reponse.status_code == 422          # matricule manquant


def test_documentation(client):
    chemins = client.get("/openapi.json").json()["paths"]
    route = chemins["/administration/stations/{nom_station}/velos"]["post"]
    assert route["tags"] == ["administration"]
    assert {"201", "404", "409", "422"} <= set(route["responses"])