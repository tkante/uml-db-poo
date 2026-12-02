from datetime import datetime, timedelta

import pytest
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError

from models.etats import EtatCourse, EtatVelo
from persistence.database import Database
from persistence.orm import (
    Base, BorneOrm, CourseOrm, ForfaitOrm, PaiementOrm, SignalementOrm,
    StationOrm, TechnicienOrm, UsagerOrm, VeloOrm,
)

DEBUT = datetime(2026, 12, 2, 10, 0)


@pytest.fixture
def session():
    db = Database("sqlite:///:memory:")
    Base.metadata.create_all(db.engine)
    with db.nouvelle_session() as session:
        yield session


@pytest.fixture
def monde(session):
    forfait = ForfaitOrm(libelle="Classique", duree_incluse_min=30, tarif_minute_supp=0.05)
    usager = UsagerOrm(identifiant="U001", nom="Diallo", prenom="Awa",
                       email="awa@exemple.fr", forfait=forfait)
    gare = StationOrm(nom="Gare", adresse="1 place de la Gare",
                      bornes=[BorneOrm(numero=i) for i in (1, 2, 3)])
    velo = VeloOrm(numero="V001", borne=gare.bornes[0])
    session.add_all([usager, gare, velo])
    session.flush()
    return usager, gare, velo


def test_composition_station_bornes(session, monde):
    _, gare, _ = monde
    assert [b.numero for b in gare.bornes] == [1, 2, 3]
    session.delete(gare)
    session.flush()
    assert session.scalars(select(BorneOrm)).all() == []


def test_borne_et_velo_lies_dans_les_deux_sens(monde):
    _, gare, velo = monde
    assert gare.bornes[0].velo is velo
    assert velo.etat is EtatVelo.DISPONIBLE          # relu comme une énumération Python


def test_une_borne_ne_tient_qu_un_velo(session, monde):
    _, gare, _ = monde
    session.add(VeloOrm(numero="V002", id_borne=gare.bornes[0].id_borne))
    with pytest.raises(IntegrityError):
        session.flush()


def test_velo_en_course_ne_peut_pas_rester_sur_une_borne(session, monde):
    _, _, velo = monde
    velo.etat = EtatVelo.EN_COURSE
    with pytest.raises(IntegrityError):
        session.flush()


def test_parcours_complet(session, monde):
    usager, gare, velo = monde
    depart = velo.borne
    velo.borne, velo.etat = None, EtatVelo.EN_COURSE
    course = CourseOrm(usager=usager, velo=velo, borne_depart=depart, date_debut=DEBUT)
    session.add(course)
    session.flush()

    velo.borne, velo.etat = gare.bornes[2], EtatVelo.DISPONIBLE
    course.date_fin, course.borne_arrivee = DEBUT + timedelta(minutes=45), gare.bornes[2]
    course.prix, course.etat = 0.75, EtatCourse.EN_ATTENTE_PAIEMENT
    course.paiement = PaiementOrm(montant=0.75)
    session.flush()

    course.paiement.confirme, course.etat = True, EtatCourse.PAYEE
    session.commit()

    relue = session.scalars(select(CourseOrm)).one()
    assert relue.usager is usager and usager.courses == [relue]
    assert relue.paiement.montant == 0.75 and relue.etat is EtatCourse.PAYEE


def test_une_seule_course_en_cours_par_usager(session, monde):
    usager, gare, velo = monde
    for _ in range(2):
        session.add(CourseOrm(usager=usager, velo=velo, borne_depart=gare.bornes[0]))
    with pytest.raises(IntegrityError):
        session.flush()


def test_course_demarree_sans_date_de_fin(session, monde):
    usager, gare, velo = monde
    session.add(CourseOrm(usager=usager, velo=velo, borne_depart=gare.bornes[0],
                          date_debut=DEBUT, date_fin=DEBUT + timedelta(minutes=5)))
    with pytest.raises(IntegrityError):
        session.flush()


def test_signalement(session, monde):
    _, _, velo = monde
    tech = TechnicienOrm(identifiant="T001", nom="Martin", prenom="Paul", matricule="M42")
    session.add(SignalementOrm(technicien=tech, velo=velo, motif="frein défectueux"))
    velo.etat = EtatVelo.HORS_SERVICE
    session.commit()
    s = session.scalars(select(SignalementOrm)).one()
    assert s.date_signalement is not None and s.velo.etat is EtatVelo.HORS_SERVICE