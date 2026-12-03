from fastapi.testclient import TestClient

from api.application import creer_application
from api.conteneur import Conteneur, LocationDep, obtenir_location
from services.location import ServiceLocation


def test_un_seul_service_par_conteneur():
    conteneur = Conteneur.en_memoire()
    assert conteneur.location is conteneur.location
    assert isinstance(conteneur.location, ServiceLocation)


def test_conteneur_en_memoire_utilisable():
    conteneur = Conteneur.en_memoire()
    conteneur.administration.creer_forfait("Classique", 30, 0.05)
    conteneur.administration.creer_station("Gare", "1 place", 2)
    conteneur.administration.ajouter_velo("V001", "Gare", 1)
    conteneur.location.creer_compte("U001", "Diallo", "Awa", "awa@exemple.fr", "Classique")
    assert conteneur.location.consulter_disponibilite("U001", "Gare") == 1


def test_conteneur_depuis_un_fichier_de_configuration(tmp_path):
    config = tmp_path / "config.ini"
    config.write_text(
        f"[base_de_donnees]\nmoteur = sqlite\n\n[sqlite]\nchemin = {tmp_path / 'api.db'}\n",
        encoding="utf-8")
    conteneur = Conteneur.depuis_configuration(config)
    conteneur.administration.creer_forfait("Classique", 30, 0.05)   # les tables existent
    conteneur.fermer()
    assert (tmp_path / "api.db").exists()


def test_injection_dans_une_route():
    conteneur = Conteneur.en_memoire()
    application = creer_application(conteneur)

    @application.get("/essai")
    def essai(location: LocationDep) -> dict[str, bool]:
        return {"meme_objet": location is conteneur.location}

    assert TestClient(application).get("/essai").json() == {"meme_objet": True}


def test_remplacer_une_dependance():
    class FauxService:
        pass

    application = creer_application(Conteneur.en_memoire())

    @application.get("/essai")
    def essai(location: LocationDep) -> dict[str, str]:
        return {"classe": type(location).__name__}

    application.dependency_overrides[obtenir_location] = FauxService
    assert TestClient(application).get("/essai").json() == {"classe": "FauxService"}


def test_fermeture_a_l_arret_du_serveur():
    fermetures = []
    conteneur = Conteneur(lambda: None, a_la_fermeture=lambda: fermetures.append(True))
    with TestClient(creer_application(conteneur)) as client:     # démarrage
        client.get("/sante")
        assert fermetures == []
    assert fermetures == [True]                                   # arrêt