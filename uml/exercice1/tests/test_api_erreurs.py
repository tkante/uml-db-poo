import pytest
from fastapi.testclient import TestClient

from api.application import creer_application
from api.conteneur import Conteneur, LocationDep
from models.erreurs import RegleMetierViolee
from services.erreurs import ConflitRessource, ErreurService, RessourceIntrouvable


@pytest.fixture
def application():
    return creer_application(Conteneur.en_memoire())


@pytest.mark.parametrize("erreur, statut, code", [
    (RessourceIntrouvable("Vélo inconnu : V999"), 404, "RESSOURCE_INTROUVABLE"),
    (ConflitRessource("La station Gare existe déjà."), 409, "CONFLIT"),
    (RegleMetierViolee("Transition interdite : EN_COURSE -> HORS_SERVICE"), 409, "REGLE_METIER"),
    (PermissionError("Awa Diallo doit d'abord s'identifier."), 403, "ACCES_REFUSE"),
    (ErreurService("Demande impossible"), 400, "DEMANDE_INVALIDE"),
])
def test_traduction(application, erreur, statut, code):
    @application.get("/essai")
    def essai():
        raise erreur

    reponse = TestClient(application).get("/essai")
    assert reponse.status_code == statut
    assert reponse.json() == {"code": code, "detail": str(erreur)}


def test_une_value_error_ordinaire_est_un_bug(application):
    @application.get("/essai")
    def essai():
        int("pas un nombre")          # ValueError de programmation, pas une règle métier

    client = TestClient(application, raise_server_exceptions=False)
    reponse = client.get("/essai")
    assert reponse.status_code == 500
    assert reponse.json() == {"code": "ERREUR_INTERNE", "detail": "Une erreur interne est survenue."}


def test_erreur_venant_d_un_vrai_service(application):
    @application.post("/essai")
    def essai(location: LocationDep):
        location.debloquer_velo("U999", "V001")

    reponse = TestClient(application).post("/essai")
    assert reponse.status_code == 404
    assert reponse.json()["detail"] == "Usager inconnu : U999"


def test_validation_pydantic_reste_en_422(application):
    from api.schemas import StationSchema

    @application.post("/essai")
    def essai(station: StationSchema):
        return station

    reponse = TestClient(application).post("/essai", json={"nom": "Gare", "nb_bornes": 0})
    assert reponse.status_code == 422
    champs = {tuple(e["loc"]) for e in reponse.json()["detail"]}
    assert champs == {("body", "adresse"), ("body", "nb_bornes")}