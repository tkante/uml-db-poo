import dataclasses
import pytest
from models.forfait import Forfait

@pytest.fixture
def classique():
    return Forfait("Classique", duree_incluse_min=30, tarif_minute_supp=0.05)

def test_trajet_dans_le_forfait(classique):
    assert classique.calculer_complement(20) == 0
    assert classique.calculer_complement(30) == 0

def test_trajet_hors_forfait(classique):
    assert classique.calculer_complement(50) == 1.0

def test_forfait_non_modifiable(classique):
    with pytest.raises(dataclasses.FrozenInstanceError):
        classique.duree_incluse_min = 60

def test_valeurs_negatives_refuses():
    with pytest.raises(ValueError):
        Forfait("Erreur", duree_incluse_min=-5, tarif_minute_supp=0.05)