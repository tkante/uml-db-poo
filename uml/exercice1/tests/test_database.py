from sqlalchemy import text
from sqlalchemy.engine import URL

from persistence.configuration import ConfigurationBase
from persistence.database import Database


def test_connexion_sqlite_en_memoire():
    db = Database("sqlite:///:memory:")
    with db.nouvelle_session() as session:
        assert session.execute(text("SELECT 1")).scalar_one() == 1


def test_cles_etrangeres_activees():
    db = Database("sqlite:///:memory:")
    with db.nouvelle_session() as session:
        assert session.execute(text("PRAGMA foreign_keys")).scalar_one() == 1


def test_database_depuis_configuration():
    config = ConfigurationBase(url=URL.create("sqlite", database=":memory:"), echo=False)
    db = Database.depuis_configuration(config)
    assert db.engine.dialect.name == "sqlite"