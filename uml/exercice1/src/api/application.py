"""Fabrique de l'application FastAPI."""
from __future__ import annotations

from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager

from fastapi import FastAPI

from api.conteneur import Conteneur
from api.erreurs import TraducteurErreurs
from api.routeurs.administration import RouteurAdministration
from api.routeurs.base import Routeur
from api.schemas import SanteReponse

from api.routeurs.location import RouteurLocation
from api.routeurs.maintenance import RouteurMaintenance

VERSION_API = "0.1.0"

def routeurs_par_defaut() -> list[Routeur]:
    return [RouteurAdministration(), RouteurLocation(), RouteurMaintenance()]


def creer_application(
        conteneur: Conteneur | None = None,
        routeurs: list[Routeur] | None = None
    ) -> FastAPI:
    """Construit une nouvelle application, prête à être servie par uvicorn."""
    if conteneur is None:
        conteneur = Conteneur.depuis_configuration()

    @asynccontextmanager
    async def cycle_de_vie(_application: FastAPI) -> AsyncGenerator[None, None]:
        try:
            yield                   # l'application tourne
        finally:
            conteneur.fermer()      # arrêt du serveur : on libère les connexions

    application = FastAPI(
        title="API Vélos en libre-service",
        version=VERSION_API,
        description="Cas d'utilisation de l'Usager et du Technicien exposés en REST.",
        lifespan=cycle_de_vie,
    )
    application.state.conteneur = conteneur

    TraducteurErreurs().installer(application)

    @application.get("/sante", tags=["supervision"])
    def sante() -> SanteReponse:
        return SanteReponse(statut="ok", version=VERSION_API)

    for routeur in routeurs if routeurs is not None else routeurs_par_defaut():
        routeur.installer(application)

    return application