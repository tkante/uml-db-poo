"""Unité de travail : un regroupement de dépôts qui partagent une même transaction."""
from __future__ import annotations

from abc import ABC, abstractmethod
from collections.abc import Callable

from models.depots import (
    DepotCourses, DepotForfaits, DepotStations, DepotTechniciens, DepotUsagers, DepotVelos,
)


class UniteDeTravail(ABC):
    """Contrat : tout ce qui est fait dans un bloc `with` est validé ensemble, ou annulé ensemble."""

    forfaits: DepotForfaits
    usagers: DepotUsagers
    techniciens: DepotTechniciens
    stations: DepotStations
    velos: DepotVelos
    courses: DepotCourses

    def __enter__(self) -> UniteDeTravail:
        return self

    def __exit__(self, *exception) -> None:
        self.annuler()          # sans effet si valider() a déjà été appelé

    @abstractmethod
    def valider(self) -> None:
        """Rend définitives toutes les modifications du bloc."""

    @abstractmethod
    def annuler(self) -> None:
        """Abandonne toutes les modifications non validées."""


# Une fonction sans paramètre qui fabrique une nouvelle unité de travail
FabriqueUniteDeTravail = Callable[[], UniteDeTravail]