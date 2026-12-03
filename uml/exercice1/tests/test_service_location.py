from datetime import datetime, timedelta

import pytest

from models.etats import EtatCourse, EtatVelo
from models.forfait import Forfait
from models.parc import Station, Velo
from persistence.database import Database
from persistence.orm import Base
from persistence.unite_de_travail_memoire import UniteDeTravailMemoire
from persistence.unite_de_travail_sqlalchemy import UniteDeTravailSqlAlchemy
from services.erreurs import ErreurService
from services.location import ServiceLocation


def fabrique_memoire(_tmp_path):
    uow = UniteDeTravailMemoire()          # la même instance sert à chaque transaction
    return lambda: uow


def fabrique_sqlalchemy(tmp_path):
    db = Database(f"sqlite:///{tmp_path / 'velos.db'}")
    Base.metadata.create_all(db.engine)
    return lambda: UniteDeTravailSqlAlchemy(db)


@pytest.fixture(params=[fabrique_memoire, fabrique_sqlalchemy], ids=["memoire", "sqlalchemy"])
def fabrique(request, tmp_path):
    fabrique = request.param(tmp_path)
    with fabrique() as uow:                # données de départ
        gare = Station("Gare", "1 place de la Gare", nb_bornes=3)
        v1, v2 = Velo("V001"), Velo("V002")
        gare.bornes[0].verrouiller(v1)
        gare.bornes[1].verrouiller(v2)
        uow.stations.enregistrer(gare)
        uow.velos.enregistrer(v1)
        uow.velos.enregistrer(v2)
        uow.forfaits.enregistrer(Forfait("Classique", 30, 0.05))
        uow.valider()
    return fabrique


def service(fabrique, paiement_accepte=True):
    return ServiceLocation(fabrique, lambda montant: paiement_accepte)


def test_parcours_complet(fabrique):
    location = service(fabrique)
    location.creer_compte("U001", "Diallo", "Awa", "awa@exemple.fr", "Classique")
    assert location.consulter_disponibilite("U001", "Gare") == 2

    location.debloquer_velo("U001", "V001")
    assert location.consulter_disponibilite("U001", "Gare") == 1

    fin = datetime.now() + timedelta(minutes=45)
    recap = location.restituer_velo("U001", "Gare", 3, date_fin=fin)
    assert recap.numero_velo == "V001" and recap.etat is EtatCourse.PAYEE
    assert recap.duree_min in (45, 46)          # 45 min + quelques millisecondes
    assert recap.prix == round((recap.duree_min - 30) * 0.05, 2)
    assert location.consulter_disponibilite("U001", "Gare") == 2

    with fabrique() as uow:                # vérification directe dans le stockage
        assert uow.velos.obtenir("V001").borne.numero == 3
        assert [c.etat for c in uow.courses.historique_de("U001")] == [EtatCourse.PAYEE]


def test_compte_en_double_refuse(fabrique):
    location = service(fabrique)
    location.creer_compte("U001", "Diallo", "Awa", "awa@exemple.fr", "Classique")
    with pytest.raises(ErreurService, match="déjà utilisé"):
        location.creer_compte("U001", "Autre", "Personne", "x@exemple.fr", "Classique")


def test_regle_metier_annule_toute_la_transaction(fabrique):
    location = service(fabrique)
    location.creer_compte("U001", "Diallo", "Awa", "awa@exemple.fr", "Classique")
    location.debloquer_velo("U001", "V001")
    with pytest.raises(ValueError, match="déjà en cours"):
        location.debloquer_velo("U001", "V002")      # 2e course interdite par le domaine

    with fabrique() as uow:
        assert uow.velos.obtenir("V002").etat is EtatVelo.DISPONIBLE


def test_borne_occupee_renvoie_none(fabrique):
    location = service(fabrique)
    location.creer_compte("U001", "Diallo", "Awa", "awa@exemple.fr", "Classique")
    location.debloquer_velo("U001", "V001")
    assert location.restituer_velo("U001", "Gare", 2) is None   # V002 y est déjà


def test_paiement_refuse(fabrique):
    location = service(fabrique, paiement_accepte=False)
    location.creer_compte("U001", "Diallo", "Awa", "awa@exemple.fr", "Classique")
    location.debloquer_velo("U001", "V001")
    recap = location.restituer_velo("U001", "Gare", 3,
                                    date_fin=datetime.now() + timedelta(hours=1))
    assert recap.etat is EtatCourse.IMPAYEE


def test_annuler_restaure_l_etat_valide(fabrique):
    with fabrique() as uow:
        uow.velos.enregistrer(Velo("V999"))
        # pas de valider() : la sortie du bloc annule
    with fabrique() as uow:
        assert uow.velos.obtenir("V999") is None