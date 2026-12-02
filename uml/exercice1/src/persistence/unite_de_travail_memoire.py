"""Unité de travail en mémoire : pour les tests, sans base de données."""
from __future__ import annotations

import copy

from persistence import depots_memoire as mem
from services.unite_de_travail import UniteDeTravail

NOMS_DEPOTS = ("forfaits", "usagers", "techniciens", "stations", "velos", "courses")


class UniteDeTravailMemoire(UniteDeTravail):
    """Les dépôts vivent aussi longtemps que cet objet ; annuler() restaure la dernière validation."""

    def __init__(self) -> None:
        self.forfaits = mem.DepotForfaitsMemoire()
        self.usagers = mem.DepotUsagersMemoire()
        self.techniciens = mem.DepotTechniciensMemoire()
        self.stations = mem.DepotStationsMemoire()
        self.velos = mem.DepotVelosMemoire()
        self.courses = mem.DepotCoursesMemoire()
        self.valider()

    def _etat(self) -> dict:
        return {nom: getattr(self, nom) for nom in NOMS_DEPOTS}

    def valider(self) -> None:
        self._instantane = copy.deepcopy(self._etat())

    def annuler(self) -> None:
        for nom, depot in copy.deepcopy(self._instantane).items():
            setattr(self, nom, depot)