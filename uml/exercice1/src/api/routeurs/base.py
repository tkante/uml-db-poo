"""Classe de base des routeurs : un routeur = un acteur = un groupe de routes."""
from __future__ import annotations

from abc import ABC, abstractmethod
from typing import ClassVar

from fastapi import APIRouter, FastAPI


class Routeur(ABC):
    """Squelette commun : chaque sous-classe déclare ses routes, la base les installe."""

    prefixe: ClassVar[str] = ""
    etiquette: ClassVar[str]

    def __init__(self) -> None:
        self.routeur = APIRouter(prefix=self.prefixe, tags=[self.etiquette])
        self._declarer_routes()

    @abstractmethod
    def _declarer_routes(self) -> None:
        """Associe chaque méthode publique à un chemin et à une méthode HTTP."""

    def installer(self, application: FastAPI) -> None:
        application.include_router(self.routeur)