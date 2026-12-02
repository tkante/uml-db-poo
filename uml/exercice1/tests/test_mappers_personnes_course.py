from datetime import datetime, timedelta

import pytest

from models.etats import EtatCourse, EtatVelo
from models.forfait import Forfait
from models.parc import Station, Velo
from models.personnes import Technicien, Usager
from persistence.database import Database
from persistence.mappers import ErreurMapping, Mappeur
from persistence.orm import (
    Base, CourseOrm, ForfaitOrm, StationOrm, TechnicienOrm, UsagerOrm, VeloOrm,
)

DEBUT = datetime(2026, 12, 2, 10, 0)


def accepte(montant):
    return True


@pytest.fixture
def db():
    db = Database("sqlite:///:memory:")
    Base.metadata.create_all(db.engine)
    return db


@pytest.fixture
def scenario_enregistre(db):
    """Rejoue le parcours de main.py et enregistre tout en base."""
    forfait = Forfait("Classique", 30, 0.05)
    awa = Usager("U001", "Diallo", "Awa", email="awa@exemple.fr", forfait=forfait)
    paul = Technicien("T001", "Martin", "Paul", matricule="M42")
    gare = Station("Gare", "1 place de la Gare", nb_bornes=3)
    v1, v2 = Velo("V001"), Velo("V002")
    gare.bornes[0].verrouiller(v1)
    gare.bornes[1].verrouiller(v2)

    awa.s_identifier("U001")
    course = awa.debloquer_velo(v1)
    course.date_debut = DEBUT
    awa.restituer_velo(gare.bornes[2], accepte, date_fin=DEBUT + timedelta(minutes=45))
    paul.s_identifier("T001")
    paul.marquer_hors_service(v2, "frein arrière défectueux")

    with db.nouvelle_session() as session:
        m = Mappeur()
        session.add(m.station_vers_orm(gare, StationOrm()))      # 1. le parc
        session.add_all([m.velo_vers_orm(v, VeloOrm()) for v in (v1, v2)])
        session.add(m.forfait_vers_orm(forfait, ForfaitOrm()))  # 2. les personnes
        session.add(m.usager_vers_orm(awa, UsagerOrm()))
        session.add(m.technicien_vers_orm(paul, TechnicienOrm()))
        session.add(m.course_vers_orm(course, CourseOrm()))     # 3. la course
        session.commit()
    return db


def test_course_relue_complete(scenario_enregistre):
    with scenario_enregistre.nouvelle_session() as session:
        course = Mappeur().course_vers_domaine(session.query(CourseOrm).one())

    assert course.etat is EtatCourse.PAYEE
    assert course.duree() == 45 and course.prix == 0.75
    assert course.paiement.confirme is True
    assert course.usager.courses == [course]
    assert course.velo.borne is course.borne_arrivee
    assert course.borne_arrivee.numero == 3


def test_usager_relu_avec_son_forfait_et_ses_courses(scenario_enregistre):
    with scenario_enregistre.nouvelle_session() as session:
        m = Mappeur()
        awa = m.usager_vers_domaine(session.query(UsagerOrm).one())
        course = m.course_vers_domaine(session.query(CourseOrm).one())

    assert awa.forfait == Forfait("Classique", 30, 0.05)
    assert awa.courses == [course] and course.usager is awa
    assert awa.course_en_cours() is None
    assert awa.est_identifie is False          # état de session : non enregistré


def test_technicien_relu_avec_ses_signalements(scenario_enregistre):
    with scenario_enregistre.nouvelle_session() as session:
        paul = Mappeur().technicien_vers_domaine(session.query(TechnicienOrm).one())

    [(velo, motif)] = paul.signalements.items()
    assert velo.numero == "V002" and velo.etat is EtatVelo.HORS_SERVICE
    assert motif == "frein arrière défectueux"


def test_signalement_non_duplique(scenario_enregistre):
    with scenario_enregistre.nouvelle_session() as session:
        m = Mappeur()
        orm = session.query(TechnicienOrm).one()
        paul = m.technicien_vers_domaine(orm)
        m.technicien_vers_orm(paul, orm)        # second enregistrement
        session.flush()
        assert len(orm.signalements) == 1


def test_usager_sans_forfait_enregistre(db):
    awa = Usager("U001", "Diallo", "Awa", email="awa@exemple.fr",
                 forfait=Forfait("Classique", 30, 0.05))
    with pytest.raises(ErreurMapping, match="forfait"):
        Mappeur().usager_vers_orm(awa, UsagerOrm())