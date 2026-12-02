"""Création des tables à partir des modèles ORM."""
from persistence.database import Database
from persistence.orm import Base


def creer_schema(database: Database) -> None:
    """Crée les tables absentes ; ne touche pas aux tables existantes ni à leurs données."""
    Base.metadata.create_all(database.engine)


def reinitialiser_schema(database: Database) -> None:
    """SUPPRIME toutes les tables et leurs données, puis les recrée vides."""
    Base.metadata.drop_all(database.engine)
    Base.metadata.create_all(database.engine)