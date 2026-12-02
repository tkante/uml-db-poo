import pytest
from models.personnes import Personne, Usager, Technicien
from models.forfait import Forfait

def test_personne_est_abstraite():
    with pytest.raises(TypeError):
        Personne("P001", "Diallo", "Awa")

def test_usager():
    f = Forfait("Classique", 30, 0.05)
    u = Usager("U001", "Diallo", "Awa", email="awa@exemple.fr", forfait=f)
    assert u.s_identifier("U001") is True 
    assert u.s_identifier("X999") is False
    assert u.numero_carte_abonne is None
    assert u.courses == []

def test_technicien():
    t = Technicien("T001", "Martin", "Paul", matricule="M42")
    assert isinstance(t, Personne)
    assert t.s_identifier("T001")