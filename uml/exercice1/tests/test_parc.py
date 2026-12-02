import pytest
from models.etats import EtatVelo 
from models.parc import Borne, Station, Velo

@pytest.fixture
def station():
    return Station("Gare", "1 place de la Gare", nb_bornes=3)

def test_station_cree_ses_bornes(station):
    assert len(station.bornes) == 3
    assert [b.numero for b in station.bornes] == [1, 2, 3]

def test_station_sans_borne_refusee():
    with pytest.raises(ValueError):
        Station("Vide", "nulle part", nb_bornes=0)


def test_verrouiller_et_deverrouiller(station):
    borne = station.bornes[0]
    velo = Velo("V001")
    assert borne.verrouiller(velo) is True
    assert velo.est_verrouille() and velo.borne is borne
    velo.deverrouiller()
    assert not velo.est_verrouille() and not borne.est_occupee()


def test_borne_occupee_refuse_un_second_velo(station):
    borne = station.bornes[0]
    borne.verrouiller(Velo("V001"))
    assert borne.verrouiller(Velo("V002")) is False

def test_nb_velos_disponibles(station):
    v1, v2 = Velo("V001"), Velo("V002")
    station.bornes[0].verrouiller(v1)
    station.bornes[1].verrouiller(v2)
    v2.changer_etat(EtatVelo.HORS_SERVICE)
    assert station.nb_velos_disponibles() == 1

def test_transitions_du_diagramme_d_etats():
    velo = Velo("V001")
    velo.changer_etat(EtatVelo.EN_COURSE)
    with pytest.raises(ValueError):
        velo.changer_etat(EtatVelo.HORS_SERVICE)   # interdit en course
    velo.changer_etat(EtatVelo.DISPONIBLE)
    velo.changer_etat(EtatVelo.HORS_SERVICE)
    velo.changer_etat(EtatVelo.EN_REPARATION)
    velo.changer_etat(EtatVelo.DISPONIBLE)
    assert velo.etat is EtatVelo.DISPONIBLE