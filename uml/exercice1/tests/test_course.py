from datetime import datetime, timedelta

import pytest
from models.course import Course
from models.etats import EtatCourse
from models.forfait import Forfait
from models.parc import Station, Velo
from models.personnes import Usager

DEBUT = datetime(2026, 12, 2, 10, 0)


@pytest.fixture
def contexte():
    forfait = Forfait("Classique", duree_incluse_min=30, tarif_minute_supp=0.05)
    usager = Usager("U001", "Diallo", "Awa", email="awa@exemple.fr", forfait=forfait)
    station = Station("Gare", "1 place de la Gare", nb_bornes=2)
    velo = Velo("V001")
    course = Course(usager, velo, station.bornes[0], date_debut=DEBUT)
    return usager, station, velo, course


def accepte(montant):
    return True


def refuse(montant):
    return False


def test_course_ajoutee_a_l_usager(contexte):
    usager, _, _, course = contexte
    assert usager.courses == [course]
    assert course.etat is EtatCourse.DEMARREE


def test_cloture_refusee_si_velo_non_verrouille(contexte):
    _, station, _, course = contexte
    with pytest.raises(ValueError):
        course.cloturer(station.bornes[1], DEBUT + timedelta(minutes=20))


def test_trajet_dans_le_forfait_payee_directement(contexte):
    _, station, velo, course = contexte
    station.bornes[1].verrouiller(velo)
    course.cloturer(station.bornes[1], DEBUT + timedelta(minutes=20))
    assert course.duree() == 20
    assert course.prix == 0
    assert course.etat is EtatCourse.PAYEE
    assert course.paiement is None


def test_trajet_hors_forfait_avec_prelevement(contexte):
    _, station, velo, course = contexte
    station.bornes[1].verrouiller(velo)
    course.cloturer(station.bornes[1], DEBUT + timedelta(minutes=50))
    assert course.prix == 1.0
    assert course.etat is EtatCourse.EN_ATTENTE_PAIEMENT
    assert course.payer(accepte) is True
    assert course.etat is EtatCourse.PAYEE
    assert course.paiement.confirme


def test_prelevement_refuse_puis_regularise(contexte):
    _, station, velo, course = contexte
    station.bornes[1].verrouiller(velo)
    course.cloturer(station.bornes[1], DEBUT + timedelta(minutes=50))
    assert course.payer(refuse) is False
    assert course.etat is EtatCourse.IMPAYEE
    assert course.payer(accepte) is True
    assert course.etat is EtatCourse.PAYEE