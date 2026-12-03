from datetime import datetime

import pytest
from pydantic import ValidationError

from api.schemas import (
    CompteCreation, EtatVeloReponse, ForfaitSchema, RecapitulatifReponse, RestitutionDemande,
    StationSchema,
)
from models.etats import EtatCourse, EtatVelo
from services.location import Recapitulatif
from services.maintenance import EtatVeloVue


def test_entree_valide_et_espaces_retires():
    station = StationSchema(nom="  Gare ", adresse="1 place de la Gare", nb_bornes=3)
    assert station.nom == "Gare"


def test_conversion_automatique_des_types():
    forfait = ForfaitSchema.model_validate(
        {"libelle": "Classique", "duree_incluse_min": "30", "tarif_minute_supp": "0.05"})
    assert forfait.duree_incluse_min == 30 and forfait.tarif_minute_supp == 0.05


@pytest.mark.parametrize("donnees, champ_en_erreur", [
    ({"nom": "Gare", "adresse": "x", "nb_bornes": 0}, "nb_bornes"),          # ge=1
    ({"nom": "", "adresse": "x", "nb_bornes": 3}, "nom"),                     # min_length=1
    ({"nom": "Gare", "adresse": "x", "nb_bornes": "trois"}, "nb_bornes"),    # pas un entier
    ({"nom": "Gare", "adresse": "x"}, "nb_bornes"),                           # champ manquant
    ({"nom": "Gare", "adresse": "x", "nb_bornes": 3, "pirate": 1}, "pirate"),  # extra="forbid"
])
def test_entrees_invalides(donnees, champ_en_erreur):
    with pytest.raises(ValidationError) as erreur:
        StationSchema.model_validate(donnees)
    assert champ_en_erreur in {e["loc"][0] for e in erreur.value.errors()}


def test_email_verifie():
    with pytest.raises(ValidationError):
        CompteCreation(identifiant="U001", nom="Diallo", prenom="Awa",
                       email="pas-un-email", libelle_forfait="Classique")


def test_entree_non_modifiable():
    station = StationSchema(nom="Gare", adresse="x", nb_bornes=3)
    with pytest.raises(ValidationError):
        station.nb_bornes = 10


def test_date_iso_8601():
    demande = RestitutionDemande.model_validate(
        {"nom_station": "Gare", "numero_borne": 3, "date_fin": "2026-12-02T10:45:00"})
    assert demande.date_fin == datetime(2026, 12, 2, 10, 45)


def test_sortie_depuis_un_dto_du_service():
    recap = Recapitulatif("V001", 46, 0.8, EtatCourse.PAYEE)
    reponse = RecapitulatifReponse.model_validate(recap)
    assert reponse.model_dump() == {
        "numero_velo": "V001", "duree_min": 46, "prix": 0.8, "etat": "PAYEE"}


def test_etat_velo_expose_par_son_nom():
    vue = EtatVeloVue("Gare", 2, "V002", EtatVelo.HORS_SERVICE)
    assert EtatVeloReponse.model_validate(vue).model_dump_json() == (
        '{"station":"Gare","numero_borne":2,"numero_velo":"V002","etat":"HORS_SERVICE"}')