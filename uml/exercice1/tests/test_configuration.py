import pytest

from persistence.configuration import (
    ErreurConfiguration,
    FabriqueUrlPostgresql,
    FabriqueUrlSqlite,
    charger_configuration,
)

INI_SQLITE = """
[base_de_donnees]
moteur = sqlite
echo = true

[sqlite]
chemin = {chemin}
"""

INI_POSTGRESQL = """
[base_de_donnees]
moteur = postgresql

[postgresql]
hote = localhost
port = 5432
base = postgres
utilisateur = postgres
variable_mot_de_passe = DB_MOT_DE_PASSE
"""


def ecrire(tmp_path, contenu):
    fichier = tmp_path / "config.ini"
    fichier.write_text(contenu, encoding="utf-8")
    return fichier


def test_sqlite_fichier(tmp_path):
    chemin_db = tmp_path / "db" / "velos.db"
    config = charger_configuration(ecrire(tmp_path, INI_SQLITE.format(chemin=chemin_db)))
    assert config.url.get_backend_name() == "sqlite"
    assert config.url.database == str(chemin_db)
    assert config.echo is True
    assert chemin_db.parent.is_dir()          # dossier créé automatiquement


def test_sqlite_memoire(tmp_path):
    config = charger_configuration(ecrire(tmp_path, INI_SQLITE.format(chemin=":memory:")))
    assert config.url.database == ":memory:"


def test_postgresql_mot_de_passe_depuis_environnement(tmp_path):
    fabriques = {
        "sqlite": FabriqueUrlSqlite(),
        "postgresql": FabriqueUrlPostgresql({"DB_MOT_DE_PASSE": "p@ss:w/rd"}),
    }
    config = charger_configuration(ecrire(tmp_path, INI_POSTGRESQL), fabriques)
    assert config.url.drivername == "postgresql+psycopg"
    assert config.url.password == "p@ss:w/rd"
    assert "p@ss" not in str(config.url)       # mot de passe masqué à l'affichage


def test_postgresql_sans_mot_de_passe(tmp_path):
    fabriques = {"postgresql": FabriqueUrlPostgresql({})}
    with pytest.raises(ErreurConfiguration, match="DB_MOT_DE_PASSE"):
        charger_configuration(ecrire(tmp_path, INI_POSTGRESQL), fabriques)


def test_moteur_inconnu(tmp_path):
    ini = "[base_de_donnees]\nmoteur = oracle\n"
    with pytest.raises(ErreurConfiguration, match="Moteur inconnu"):
        charger_configuration(ecrire(tmp_path, ini))


def test_fichier_absent(tmp_path):
    with pytest.raises(ErreurConfiguration, match="introuvable"):
        charger_configuration(tmp_path / "absent.ini")