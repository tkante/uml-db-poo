from models.etats import EtatVelo, EtatCourse

def test_etats_velo():
    assert EtatVelo.DISPONIBLE.name == "DISPONIBLE"
    assert len(EtatVelo) == 4


def test_etats_course():
    assert EtatCourse.PAYEE in EtatCourse