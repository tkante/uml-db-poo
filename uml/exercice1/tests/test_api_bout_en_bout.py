"""Bout en bout : vraie configuration, vraie base SQLite, application redémarrée."""
from datetime import datetime, timedelta

import pytest
from fastapi.testclient import TestClient

from api.application import creer_application
from api.conteneur import Conteneur
from api.serveur import ConfigurationServeur, charger_configuration_serveur

AWA = {"X-Identifiant-Usager": "U001"}
PAUL = {"X-Identifiant-Technicien": "T001"}


@pytest.fixture
def config(tmp_path):
    fichier = tmp_path / "config.ini"
    fichier.write_text(
        "[base_de_donnees]\nmoteur = sqlite\n\n"
        f"[sqlite]\nchemin = {tmp_path / 'velos.db'}\n\n"
        "[api]\nport = 8080\n",
        encoding="utf-8")
    return fichier


def demarrer(config) -> TestClient:
    return TestClient(creer_application(Conteneur.depuis_configuration(config)))


def test_configuration_du_serveur(config, tmp_path):
    assert charger_configuration_serveur(config) == ConfigurationServeur(port=8080)
    sans_section = tmp_path / "minimal.ini"
    sans_section.write_text("[base_de_donnees]\nmoteur = sqlite\n", encoding="utf-8")
    assert charger_configuration_serveur(sans_section) == ConfigurationServeur()


def test_scenario_complet_puis_redemarrage(config):
    # --- Premier démarrage : mise en place et parcours complet ---
    with demarrer(config) as client:
        for chemin, corps in [
            ("/administration/forfaits",
             {"libelle": "Classique", "duree_incluse_min": 30, "tarif_minute_supp": 0.05}),
            ("/administration/stations",
             {"nom": "Gare", "adresse": "1 place de la Gare", "nb_bornes": 3}),
            ("/administration/stations/Gare/velos", {"numero": "V001", "numero_borne": 1}),
            ("/administration/stations/Gare/velos", {"numero": "V002", "numero_borne": 2}),
            ("/administration/techniciens",
             {"identifiant": "T001", "nom": "Martin", "prenom": "Paul", "matricule": "M42"}),
            ("/usagers", {"identifiant": "U001", "nom": "Diallo", "prenom": "Awa",
                          "email": "awa@exemple.fr", "libelle_forfait": "Classique"}),
        ]:
            assert client.post(chemin, json=corps).status_code == 201

        assert client.post("/courses", json={"numero_velo": "V001"}, headers=AWA).status_code == 201
        fin = (datetime.now() + timedelta(minutes=45)).isoformat()
        recap = client.post("/courses/en-cours/restitution",
                            json={"nom_station": "Gare", "numero_borne": 3, "date_fin": fin},
                            headers=AWA).json()
        assert recap["etat"] == "PAYEE"
        assert client.post("/maintenance/velos/V002/signalements",
                           json={"motif": "frein"}, headers=PAUL).status_code == 201

    # --- Second démarrage : tout a été conservé dans la base ---
    with demarrer(config) as client:
        etat = client.get("/maintenance/velos", headers=PAUL).json()
        assert [(v["numero_velo"], v["numero_borne"], v["etat"]) for v in etat] == [
            ("V002", 2, "HORS_SERVICE"), ("V001", 3, "DISPONIBLE")]
        assert client.get("/stations/Gare/disponibilite",
                          headers=AWA).json()["velos_disponibles"] == 1
        assert client.post("/usagers", json={
            "identifiant": "U001", "nom": "X", "prenom": "Y", "email": "x@exemple.fr",
            "libelle_forfait": "Classique"}).status_code == 409


def test_documentation_complete(config):
    with demarrer(config) as client:
        schema = client.get("/openapi.json").json()
    etiquettes = {etiquette for route in schema["paths"].values()
                  for operation in route.values() for etiquette in operation["tags"]}
    assert etiquettes == {"supervision", "administration", "location", "maintenance"}
    assert len(schema["paths"]) == 12