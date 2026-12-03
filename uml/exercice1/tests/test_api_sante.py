from fastapi.testclient import TestClient

from api.application import VERSION_API, creer_application
from api.conteneur import Conteneur


def test_sante():
    client = TestClient(creer_application(Conteneur.en_memoire()))
    reponse = client.get("/sante")
    assert reponse.status_code == 200
    assert reponse.json() == {"statut": "ok", "version": VERSION_API}


def test_documentation_generee():
    client = TestClient(creer_application(Conteneur.en_memoire()))
    schema = client.get("/openapi.json").json()
    assert schema["info"]["title"] == "API Vélos en libre-service"
    assert "/sante" in schema["paths"]


def test_chaque_appel_cree_une_application_neuve():
    conteneur = Conteneur.en_memoire()
    assert creer_application(conteneur) is not creer_application(conteneur)