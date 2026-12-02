"""Spécifique à SQLAlchemy : les données survivent à la fermeture de la session."""
import pytest

from models.etats import EtatVelo
from models.forfait import Forfait
from models.parc import Station, Velo
from models.personnes import Technicien, Usager
from persistence import depots_sqlalchemy as sql
from persistence.database import Database
from persistence.mappers import Mappeur
from persistence.orm import Base


@pytest.fixture
def db(tmp_path):
    db = Database(f"sqlite:///{tmp_path / 'velos.db'}")
    Base.metadata.create_all(db.engine)
    return db


def test_ecrire_puis_relire_dans_une_autre_session(db):
    with db.nouvelle_session() as session:
        mappeur = Mappeur()
        gare = Station("Gare", "1 place de la Gare", nb_bornes=2)
        velo = Velo("V001")
        gare.bornes[0].verrouiller(velo)
        sql.DepotStationsSql(session, mappeur).enregistrer(gare)
        sql.DepotVelosSql(session, mappeur).enregistrer(velo)
        forfait = Forfait("Classique", 30, 0.05)
        sql.DepotForfaitsSql(session, mappeur).enregistrer(forfait)
        sql.DepotUsagersSql(session, mappeur).enregistrer(
            Usager("U001", "Diallo", "Awa", email="awa@exemple.fr", forfait=forfait))
        session.commit()

    with db.nouvelle_session() as session:
        mappeur = Mappeur()
        station = sql.DepotStationsSql(session, mappeur).obtenir("Gare")
        velo = sql.DepotVelosSql(session, mappeur).obtenir("V001")
        awa = sql.DepotUsagersSql(session, mappeur).obtenir("U001")

    assert velo.borne is station.bornes[0]
    assert station.nb_velos_disponibles() == 1
    assert awa.forfait.libelle == "Classique"


def test_mise_a_jour_sans_doublon(db):
    with db.nouvelle_session() as session:
        mappeur = Mappeur()
        velos = sql.DepotVelosSql(session, mappeur)
        velos.enregistrer(Velo("V001"))
        session.commit()

    with db.nouvelle_session() as session:
        mappeur = Mappeur()
        velos = sql.DepotVelosSql(session, mappeur)
        velo = velos.obtenir("V001")
        velo.changer_etat(EtatVelo.HORS_SERVICE)
        velos.enregistrer(velo)
        session.commit()

    with db.nouvelle_session() as session:
        velos = sql.DepotVelosSql(session, Mappeur())
        assert [v.etat for v in velos.lister()] == [EtatVelo.HORS_SERVICE]


def test_enregistrer_un_objet_detache_par_sa_cle(db):
    with db.nouvelle_session() as session:
        sql.DepotTechniciensSql(session, Mappeur()).enregistrer(
            Technicien("T001", "Martin", "Paul", matricule="M42"))
        session.commit()

    with db.nouvelle_session() as session:
        depot = sql.DepotTechniciensSql(session, Mappeur())
        depot.enregistrer(Technicien("T001", "Martin", "Paul", matricule="M43"))
        session.commit()
        assert [t.matricule for t in depot.lister()] == ["M43"]