"""Connexion à la base de données : une seule responsabilité (S de SOLID).

Étape 1 : connexion.
"""
from __future__ import annotations

from sqlalchemy import create_engine, event
from sqlalchemy.engine import URL, Engine, make_url
from sqlalchemy.orm import Session, sessionmaker

from persistence.configuration import ConfigurationBase


def _activer_cles_etrangeres_sqlite(connexion_dbapi, _enregistrement) -> None:
    curseur = connexion_dbapi.cursor()
    curseur.execute("PRAGMA foreign_keys=ON")
    curseur.close()


class Database:
    """Crée le moteur SQLAlchemy et fabrique des sessions."""

    def __init__(self, url: str | URL, echo: bool = False) -> None:
        url = make_url(url)
        self._engine: Engine = create_engine(url, echo=echo)
        if url.get_backend_name() == "sqlite":
            event.listen(self._engine, "connect", _activer_cles_etrangeres_sqlite)
        self._fabrique_sessions = sessionmaker(bind=self._engine, expire_on_commit=False)

    @classmethod
    def depuis_configuration(cls, configuration: ConfigurationBase) -> Database:
        return cls(configuration.url, echo=configuration.echo)

    @property
    def engine(self) -> Engine:
        return self._engine

    def nouvelle_session(self) -> Session:
        return self._fabrique_sessions()    