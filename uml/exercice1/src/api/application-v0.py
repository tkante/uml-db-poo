"""Fabrique de l'application FastAPI."""
from __future__ import annotations

from fastapi import FastAPI

from api.schemas import SanteReponse

VERSION_API = "0.1.0"


def creer_application() -> FastAPI:
    """Construit une nouvelle application, prête à être servie par uvicorn."""
    application = FastAPI(
        title="API Vélos en libre-service",
        version=VERSION_API,
        description="Cas d'utilisation de l'Usager et du Technicien exposés en REST.",
    )

    # @application.get("/sante", tags=["supervision"])
    # def sante() -> dict[str, str]:
    #     return {"statut": "ok", "version": VERSION_API}

    @application.get("/sante", tags=["supervision"])
    def sante() -> SanteReponse:
        return SanteReponse(statut="ok", version=VERSION_API)
    
    return application