from datetime import timedelta

import pytest
from models.etats import EtatCourse, EtatVelo
from models.forfait import Forfait
from models.parc import Station, Velo
from models.personnes import Technicien, Usager


def accepte(montant):
    return True


@pytest.fixture
def monde():
    forfait = Forfait("Classique", duree_incluse_min=30, tarif_minute_supp=0.05)
    usager = Usager.creer_compte("U001", "Diallo", "Awa", "awa@exemple.fr", forfait)
    technicien = Technicien("T001", "Martin", "Paul", matricule="M42")
    gare = Station("Gare", "1 place de la Gare", nb_bornes=3)
    velo = Velo("V001")
    gare.bornes[0].verrouiller(velo)
    return usager, technicien, gare, velo


def test_debloquer_exige_identification(monde):
    usager, _, _, velo = monde
    with pytest.raises(PermissionError):
        usager.debloquer_velo(velo)


def test_parcours_complet_hors_forfait(monde):
    usager, _, gare, velo = monde
    usager.s_identifier("U001")
    assert usager.consulter_disponibilite(gare) == 1

    course = usager.debloquer_velo(velo)
    assert velo.etat is EtatVelo.EN_COURSE
    assert gare.nb_velos_disponibles() == 0

    fin = course.date_debut + timedelta(minutes=50)
    course = usager.restituer_velo(gare.bornes[2], accepte, date_fin=fin)
    assert course.prix == 1.0
    assert course.etat is EtatCourse.PAYEE
    assert velo.etat is EtatVelo.DISPONIBLE
    assert gare.nb_velos_disponibles() == 1


def test_restitution_sur_borne_occupee(monde):
    usager, _, gare, velo = monde
    usager.s_identifier("U001")
    usager.debloquer_velo(velo)
    gare.bornes[1].verrouiller(Velo("V002"))
    assert usager.restituer_velo(gare.bornes[1], accepte) is None
    assert usager.course_en_cours() is not None


def test_technicien_marque_hors_service(monde):
    _, technicien, gare, velo = monde
    technicien.s_identifier("T001")
    assert technicien.consulter_etat([gare]) == [velo]
    technicien.marquer_hors_service(velo, "pneu crevé")
    assert velo.etat is EtatVelo.HORS_SERVICE
    assert technicien.signalements[velo] == "pneu crevé"
    assert gare.nb_velos_disponibles() == 0


def test_hors_service_interdit_pendant_une_course(monde):
    usager, technicien, _, velo = monde
    usager.s_identifier("U001")
    technicien.s_identifier("T001")
    usager.debloquer_velo(velo)
    with pytest.raises(ValueError):
        technicien.marquer_hors_service(velo, "bruit suspect")