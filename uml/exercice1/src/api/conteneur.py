"""Conteneur de dépendances : assemble les objets une fois, puis les fournit à FastAPI."""
from __future__ import annotations

import logging
import os
from collections.abc import Callable
from functools import cached_property
from pathlib import Path
from typing import Annotated

from fastapi import Depends, Request

from models.course import ServicePaiement
from persistence.configuration import CHEMIN_CONFIG_PAR_DEFAUT, charger_configuration
from persistence.database import Database
from persistence.schema import creer_schema
from persistence.unite_de_travail_memoire import UniteDeTravailMemoire
from persistence.unite_de_travail_sqlalchemy import UniteDeTravailSqlAlchemy
from services.administration import ServiceAdministration
from services.location import ServiceLocation
from services.maintenance import ServiceMaintenance
from services.unite_de_travail import FabriqueUniteDeTravail

journal = logging.getLogger(__name__)


def paiement_simule(montant: float) -> bool:
    """Simulation de l'acteur externe « Service de paiement » : accepte toujours."""
    journal.info("Prélèvement simulé de %.2f €", montant)
    return True


class Conteneur:
    """Sait construire les services ; ne contient aucune règle métier."""

    def __init__(
        self,
        unite_de_travail: FabriqueUniteDeTravail,
        service_paiement: ServicePaiement = paiement_simule,
        a_la_fermeture: Callable[[], None] = lambda: None,
    ) -> None:
        self._unite_de_travail = unite_de_travail
        self._service_paiement = service_paiement
        self._a_la_fermeture = a_la_fermeture

    # ------------------------- fabriques -------------------------
    @classmethod
    def depuis_configuration(cls, chemin: str | Path | None = None) -> Conteneur:
        """Production : base décrite par config.ini (chemin surchargeable par VELOS_CONFIG)."""
        chemin = chemin or os.environ.get("VELOS_CONFIG", CHEMIN_CONFIG_PAR_DEFAUT)
        database = Database.depuis_configuration(charger_configuration(chemin))
        creer_schema(database)
        return cls(
            lambda: UniteDeTravailSqlAlchemy(database),
            a_la_fermeture=database.engine.dispose,
        )

    @classmethod
    def en_memoire(cls, service_paiement: ServicePaiement = paiement_simule) -> Conteneur:
        """Tests : aucune base, données conservées tant que le conteneur existe."""
        unite = UniteDeTravailMemoire()
        return cls(lambda: unite, service_paiement)

    # ------------------- services (créés une seule fois) -------------------
    @cached_property
    def administration(self) -> ServiceAdministration:
        return ServiceAdministration(self._unite_de_travail)

    @cached_property
    def location(self) -> ServiceLocation:
        return ServiceLocation(self._unite_de_travail, self._service_paiement)

    @cached_property
    def maintenance(self) -> ServiceMaintenance:
        return ServiceMaintenance(self._unite_de_travail)

    def fermer(self) -> None:
        self._a_la_fermeture()


# ---------------------------------------------------------------------
# Fonctions de dépendance pour FastAPI
# ---------------------------------------------------------------------
def obtenir_conteneur(request: Request) -> Conteneur:
    return request.app.state.conteneur


ConteneurDep = Annotated[Conteneur, Depends(obtenir_conteneur)]


def obtenir_administration(conteneur: ConteneurDep) -> ServiceAdministration:
    return conteneur.administration


def obtenir_location(conteneur: ConteneurDep) -> ServiceLocation:
    return conteneur.location


def obtenir_maintenance(conteneur: ConteneurDep) -> ServiceMaintenance:
    return conteneur.maintenance


AdministrationDep = Annotated[ServiceAdministration, Depends(obtenir_administration)]
LocationDep = Annotated[ServiceLocation, Depends(obtenir_location)]
MaintenanceDep = Annotated[ServiceMaintenance, Depends(obtenir_maintenance)]