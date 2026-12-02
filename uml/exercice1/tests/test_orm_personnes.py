import pytest
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError

from persistence.database import Database
from persistence.orm import Base, ForfaitOrm, PersonneOrm, TechnicienOrm, UsagerOrm


@pytest.fixture
def session():
    db = Database("sqlite:///:memory:")
    Base.metadata.create_all(db.engine)
    with db.nouvelle_session() as session:
        yield session


@pytest.fixture
def forfait(session):
    f = ForfaitOrm(libelle="Classique", duree_incluse_min=30, tarif_minute_supp=0.05)
    session.add(f)
    session.flush()
    return f


def test_tables_creees():
    assert {"forfait", "personne", "usager", "technicien"} <= set(Base.metadata.tables)


def test_enregistrer_et_relire_un_usager(session, forfait):
    session.add(UsagerOrm(identifiant="U001", nom="Diallo", prenom="Awa",
                          email="awa@exemple.fr", forfait=forfait))
    session.commit()

    u = session.scalars(select(UsagerOrm).where(UsagerOrm.identifiant == "U001")).one()
    assert u.forfait.libelle == "Classique"
    assert u.forfait.tarif_minute_supp == 0.05
    assert u.type_personne == "USAGER"


def test_requete_polymorphe(session, forfait):
    session.add_all([
        UsagerOrm(identifiant="U001", nom="Diallo", prenom="Awa",
                  email="awa@exemple.fr", forfait=forfait),
        TechnicienOrm(identifiant="T001", nom="Martin", prenom="Paul", matricule="M42"),
    ])
    session.commit()

    personnes = session.scalars(select(PersonneOrm).order_by(PersonneOrm.identifiant)).all()
    assert [type(p) for p in personnes] == [TechnicienOrm, UsagerOrm]


def test_forfait_negatif_refuse(session):
    session.add(ForfaitOrm(libelle="Erreur", duree_incluse_min=-1, tarif_minute_supp=0))
    with pytest.raises(IntegrityError):
        session.flush()


def test_email_unique(session, forfait):
    for ident in ("U001", "U002"):
        session.add(UsagerOrm(identifiant=ident, nom="X", prenom="Y",
                              email="meme@exemple.fr", forfait=forfait))
    with pytest.raises(IntegrityError):
        session.flush()