"""Tests de contrat : toute implémentation des dépôts doit les réussir (principe L)."""
from datetime import datetime, timedelta
from types import SimpleNamespace

import pytest

from models.depots import Depot
from models.etats import EtatVelo
from models.forfait import Forfait
from models.parc import Station, Velo
from models.personnes import Usager
from persistence import depots_memoire as mem
from persistence import depots_sqlalchemy as sql
from persistence.database import Database
from persistence.mappers import Mappeur
from persistence.orm import Base

DEBUT = datetime(2026, 12, 2, 10, 0)
NOMS = ("forfaits", "usagers", "techniciens", "stations", "velos", "courses")


def depots_memoire():
    return SimpleNamespace(
        forfaits=mem.DepotForfaitsMemoire(), usagers=mem.DepotUsagersMemoire(),
        techniciens=mem.DepotTechniciensMemoire(), stations=mem.DepotStationsMemoire(),
        velos=mem.DepotVelosMemoire(), courses=mem.DepotCoursesMemoire(),
    )


def depots_sqlalchemy():
    db = Database("sqlite:///:memory:")
    Base.metadata.create_all(db.engine)
    session, mappeur = db.nouvelle_session(), Mappeur()
    classes = (sql.DepotForfaitsSql, sql.DepotUsagersSql, sql.DepotTechniciensSql,
               sql.DepotStationsSql, sql.DepotVelosSql, sql.DepotCoursesSql)
    return SimpleNamespace(**{nom: cls(session, mappeur) for nom, cls in zip(NOMS, classes)})


@pytest.fixture(params=[depots_memoire, depots_sqlalchemy], ids=["memoire", "sqlalchemy"])
def depots(request):
    return request.param()


# Chaque entrée : (nom du dépôt, fabrique d'un objet, sa clé)
CAS_A_CLE = [
    ("forfaits", lambda: Forfait("Classique", 30, 0.05), "Classique"),
    ("stations", lambda: Station("Gare", "1 place", nb_bornes=2), "Gare"),
    ("velos", lambda: Velo("V001"), "V001"),
]


@pytest.fixture(params=CAS_A_CLE, ids=[cas[0] for cas in CAS_A_CLE])
def cas(request, depots):
    nom, fabrique_objet, cle = request.param
    return getattr(depots, nom), fabrique_objet, cle


def test_est_un_depot(cas):
    depot, _, _ = cas
    assert isinstance(depot, Depot)


def test_obtenir_inconnu_renvoie_none(cas):
    depot, _, _ = cas
    assert depot.obtenir("inconnu") is None


def test_enregistrer_puis_obtenir(cas):
    depot, fabrique_objet, cle = cas
    objet = fabrique_objet()
    depot.enregistrer(objet)
    assert depot.obtenir(cle) is objet
    assert len(depot.lister()) == 1


def test_enregistrer_deux_fois_ne_duplique_pas(cas):
    depot, fabrique_objet, _ = cas
    objet = fabrique_objet()
    depot.enregistrer(objet)
    depot.enregistrer(objet)
    assert len(depot.lister()) == 1


def test_contrat_abstrait_non_instanciable():
    with pytest.raises(TypeError):
        Depot()


def test_velos_par_etat(depots):
    v1, v2 = Velo("V001"), Velo("V002")
    v2.changer_etat(EtatVelo.HORS_SERVICE)
    depots.velos.enregistrer(v1)
    depots.velos.enregistrer(v2)
    assert depots.velos.par_etat(EtatVelo.HORS_SERVICE) == [v2]


def test_courses_en_cours_et_historique(depots):
    forfait = Forfait("Classique", 30, 0.05)
    usager = Usager("U001", "Diallo", "Awa", email="awa@exemple.fr", forfait=forfait)
    gare = Station("Gare", "1 place", nb_bornes=2)
    velo = Velo("V001")
    gare.bornes[0].verrouiller(velo)
    depots.stations.enregistrer(gare)
    depots.velos.enregistrer(velo)
    depots.forfaits.enregistrer(forfait)
    depots.usagers.enregistrer(usager)

    usager.s_identifier("U001")
    ancienne = usager.debloquer_velo(velo)
    ancienne.date_debut = DEBUT
    usager.restituer_velo(gare.bornes[1], lambda m: True, date_fin=DEBUT + timedelta(minutes=10))
    actuelle = usager.debloquer_velo(velo)
    depots.velos.enregistrer(velo)
    depots.courses.enregistrer(actuelle)
    depots.courses.enregistrer(ancienne)

    assert depots.courses.en_cours_de("U001") is actuelle
    assert depots.courses.historique_de("U001") == [ancienne, actuelle]
    assert depots.courses.en_cours_de("X999") is None