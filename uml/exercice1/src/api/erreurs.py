"""Traduction des erreurs du domaine et des services en réponses HTTP."""
from __future__ import annotations

import logging
from collections.abc import Callable, Mapping
from dataclasses import dataclass
from typing import Any

from fastapi import FastAPI, Request, status
from fastapi.responses import JSONResponse

from api.schemas import ErreurReponse
from models.erreurs import RegleMetierViolee
from services.erreurs import ConflitRessource, ErreurService, RessourceIntrouvable

journal = logging.getLogger(__name__)


@dataclass(frozen=True)
class Traduction:
    statut: int
    code: str


# Table de traduction : ajouter une erreur = ajouter une ligne (principe O)
TRADUCTIONS: dict[type[Exception], Traduction] = {
    RessourceIntrouvable: Traduction(status.HTTP_404_NOT_FOUND, "RESSOURCE_INTROUVABLE"),
    ConflitRessource: Traduction(status.HTTP_409_CONFLICT, "CONFLIT"),
    RegleMetierViolee: Traduction(status.HTTP_409_CONFLICT, "REGLE_METIER"),
    PermissionError: Traduction(status.HTTP_403_FORBIDDEN, "ACCES_REFUSE"),
    ErreurService: Traduction(status.HTTP_400_BAD_REQUEST, "DEMANDE_INVALIDE"),
}


def reponse_erreur(statut: int, code: str, detail: str) -> JSONResponse:
    corps = ErreurReponse(code=code, detail=detail)
    return JSONResponse(status_code=statut, content=corps.model_dump())


class TraducteurErreurs:
    """Installe sur une application un gestionnaire par type d'erreur connu."""

    def __init__(self, traductions: Mapping[type[Exception], Traduction] = TRADUCTIONS) -> None:
        self._traductions = traductions

    def installer(self, application: FastAPI) -> None:
        for type_erreur, traduction in self._traductions.items():
            application.add_exception_handler(type_erreur, self._gestionnaire(traduction))
        application.add_exception_handler(Exception, self._erreur_inattendue)

    @staticmethod
    def _gestionnaire(traduction: Traduction) -> Callable[[Request, Exception], JSONResponse]:
        def gerer(_requete: Request, erreur: Exception) -> JSONResponse:
            return reponse_erreur(traduction.statut, traduction.code, str(erreur))
        return gerer

    @staticmethod
    def _erreur_inattendue(requete: Request, erreur: Exception) -> JSONResponse:
        journal.exception("Erreur inattendue sur %s %s", requete.method, requete.url.path)
        return reponse_erreur(
            status.HTTP_500_INTERNAL_SERVER_ERROR, "ERREUR_INTERNE",
            "Une erreur interne est survenue.",
        )


def reponses_erreurs(*statuts: int) -> dict[int | str, dict[str, Any]]:
    """Décrit, pour la documentation OpenAPI, les erreurs qu'une route peut renvoyer."""
    return {statut: {"model": ErreurReponse} for statut in statuts}