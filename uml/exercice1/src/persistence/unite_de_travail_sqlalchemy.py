"""Unité de travail SQLAlchemy : une session, un mappeur, six dépôts."""
from __future__ import annotations

from persistence import depots_sqlalchemy as sql
from persistence.database import Database
from persistence.mappers import Mappeur
from services.unite_de_travail import UniteDeTravail


class UniteDeTravailSqlAlchemy(UniteDeTravail):
    def __init__(self, database: Database) -> None:
        self._database = database

    def __enter__(self) -> UniteDeTravailSqlAlchemy:
        self._session = self._database.nouvelle_session()
        mappeur = Mappeur()                      # une seule carte d'identité pour tous
        self.forfaits = sql.DepotForfaitsSql(self._session, mappeur)
        self.usagers = sql.DepotUsagersSql(self._session, mappeur)
        self.techniciens = sql.DepotTechniciensSql(self._session, mappeur)
        self.stations = sql.DepotStationsSql(self._session, mappeur)
        self.velos = sql.DepotVelosSql(self._session, mappeur)
        self.courses = sql.DepotCoursesSql(self._session, mappeur)
        return self

    def __exit__(self, *exception) -> None:
        super().__exit__(*exception)
        self._session.close()

    def valider(self) -> None:
        self._session.commit()

    def annuler(self) -> None:
        self._session.rollback()