from datetime import datetime, timedelta

import pytest
from fastapi.testclient import TestClient

from api.application import creer_application
from api.conteneur import Conteneur

AWA = {"X-Identifiant-Usager": "U001"}


def preparer(conteneur: Conteneur) -> TestClient:
    client = TestClient(creer_application(conteneur))
    client.post("/administration/forfaits",
                json={"libelle": "Classique", "duree_incluse_min": 30, "tarif_minute_supp": 0.05})
    client.post("/administration/stations",
                json={"nom": "Gare", "adresse": "1 place de la Gare", "nb_bornes": 3})
    for numero, borne in (("V001", 1), ("V002", 2)):
        client.post("/administration/stations/Gare/velos",
                    json={"numero": numero, "numero_borne": borne})
    client.post("/usagers", json={"identifiant": "U001", "nom": "Diallo", "prenom": "Awa",
                                  "email": "awa@exemple.fr", "libelle_forfait": "Classique"})
    return client


@pytest.fixture
def client():
    return preparer(Conteneur.en_memoire())


def disponibles(client):
    return client.get("/stations/Gare/disponibilite", headers=AWA).json()["velos_disponibles"]


def test_parcours_complet(client):
    assert disponibles(client) == 2

    reponse = client.post("/courses", json={"numero_velo": "V001"}, headers=AWA)
    assert reponse.status_code == 201
    assert reponse.json() == {"numero_velo": "V001", "etat": "DEMARREE"}
    assert disponibles(client) == 1

    fin = (datetime.now() + timedelta(minutes=45)).isoformat()
    reponse = client.post("/courses/en-cours/restitution",
                          json={"nom_station": "Gare", "numero_borne": 3, "date_fin": fin},
                          headers=AWA)
    assert reponse.status_code == 200
    recap = reponse.json()
    assert recap["etat"] == "PAYEE" and recap["duree_min"] in (45, 46)
    assert disponibles(client) == 2


def test_compte_en_double(client):
    reponse = client.post("/usagers", json={"identifiant": "U001", "nom": "X", "prenom": "Y",
                                            "email": "x@exemple.fr",
                                            "libelle_forfait": "Classique"})
    assert reponse.status_code == 409


def test_forfait_inconnu(client):
    reponse = client.post("/usagers", json={"identifiant": "U002", "nom": "X", "prenom": "Y",
                                            "email": "x@exemple.fr", "libelle_forfait": "Or"})
    assert reponse.status_code == 404
    assert reponse.json()["detail"] == "Forfait inconnu : Or"


def test_en_tete_d_identification_obligatoire(client):
    reponse = client.get("/stations/Gare/disponibilite")
    assert reponse.status_code == 422
    assert reponse.json()["detail"][0]["loc"] == ["header", "X-Identifiant-Usager"]


def test_usager_inconnu(client):
    reponse = client.post("/courses", json={"numero_velo": "V001"},
                          headers={"X-Identifiant-Usager": "U999"})
    assert reponse.status_code == 404


def test_deux_courses_en_meme_temps(client):
    client.post("/courses", json={"numero_velo": "V001"}, headers=AWA)
    reponse = client.post("/courses", json={"numero_velo": "V002"}, headers=AWA)
    assert reponse.status_code == 409
    assert reponse.json() == {"code": "REGLE_METIER", "detail": "Une course est déjà en cours."}


def test_borne_occupee(client):
    client.post("/courses", json={"numero_velo": "V001"}, headers=AWA)
    reponse = client.post("/courses/en-cours/restitution",
                          json={"nom_station": "Gare", "numero_borne": 2}, headers=AWA)
    assert reponse.status_code == 409
    assert "occupée ou hors service" in reponse.json()["detail"]


def test_paiement_refuse():
    client = preparer(Conteneur.en_memoire(service_paiement=lambda montant: False))
    client.post("/courses", json={"numero_velo": "V001"}, headers=AWA)
    fin = (datetime.now() + timedelta(hours=1)).isoformat()
    reponse = client.post("/courses/en-cours/restitution",
                          json={"nom_station": "Gare", "numero_borne": 3, "date_fin": fin},
                          headers=AWA)
    assert reponse.status_code == 200
    assert reponse.json()["etat"] == "IMPAYEE"