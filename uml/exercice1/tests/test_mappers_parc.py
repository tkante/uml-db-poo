import pytest

from models.etats import EtatVelo
from models.forfait import Forfait
from models.parc import Station, Velo
from persistence.database import Database
from persistence.mappers import ErreurMapping, Mappeur
from persistence.orm import Base, ForfaitOrm, StationOrm, VeloOrm


@pytest.fixture
def db():
    db = Database("sqlite:///:memory:")
    Base.metadata.create_all(db.engine)
    return db


def test_forfait_aller_retour(db):
    forfait = Forfait("Classique", 30, 0.05)
    with db.nouvelle_session() as session:
        session.add(Mappeur().forfait_vers_orm(forfait, ForfaitOrm()))
        session.commit()

    with db.nouvelle_session() as session:
        relu = Mappeur().forfait_vers_domaine(session.query(ForfaitOrm).one())
    assert relu == forfait                    # valeur : égalité par contenu
    assert relu is not forfait                # mais nouvel objet


def test_station_et_velo_aller_retour(db):
    gare = Station("Gare", "1 place de la Gare", nb_bornes=3)
    velo = Velo("V001")
    gare.bornes[1].verrouiller(velo)
    gare.bornes[2].en_service = False

    with db.nouvelle_session() as session:
        mappeur = Mappeur()
        session.add(mappeur.station_vers_orm(gare, StationOrm()))
        session.add(mappeur.velo_vers_orm(velo, VeloOrm()))
        session.commit()

    with db.nouvelle_session() as session:
        mappeur = Mappeur()
        relu = mappeur.velo_vers_domaine(session.query(VeloOrm).one())
        station = mappeur.station_vers_domaine(session.query(StationOrm).one())

    assert relu.etat is EtatVelo.DISPONIBLE
    assert relu.borne is station.bornes[1] and station.bornes[1].velo is relu
    assert station.bornes[2].en_service is False
    assert station.nb_velos_disponibles() == 1


def test_un_seul_objet_metier_par_ligne(db):
    with db.nouvelle_session() as session:
        gare = Station("Gare", "1 place", nb_bornes=1)
        velo = Velo("V001")
        gare.bornes[0].verrouiller(velo)
        mappeur = Mappeur()
        session.add(mappeur.station_vers_orm(gare, StationOrm()))
        session.add(mappeur.velo_vers_orm(velo, VeloOrm()))
        session.commit()

    with db.nouvelle_session() as session:
        mappeur = Mappeur()
        velo_orm = session.query(VeloOrm).one()
        assert mappeur.velo_vers_domaine(velo_orm) is mappeur.velo_vers_domaine(velo_orm)


def test_velo_sur_borne_non_enregistree(db):
    gare = Station("Gare", "1 place", nb_bornes=1)
    velo = Velo("V001")
    gare.bornes[0].verrouiller(velo)
    with pytest.raises(ErreurMapping):
        Mappeur().velo_vers_orm(velo, VeloOrm())