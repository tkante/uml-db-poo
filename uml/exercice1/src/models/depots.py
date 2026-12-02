"""Contrats abstraits des dépôts : ce que le domaine attend du stockage, sans dire comment."""
from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Generic, TypeVar

from models.course import Course
from models.etats import EtatVelo
from models.forfait import Forfait
from models.parc import Station, Velo
from models.personnes import Technicien, Usager

T = TypeVar("T")   # type de l'objet stocké
K = TypeVar("K")   # type de sa clé métier


class Depot(ABC, Generic[T, K]):
    """Contrat commun aux objets qui ont une clé métier."""

    @abstractmethod
    def enregistrer(self, objet: T) -> None:
        """Ajoute l'objet, ou met à jour celui qui a la même clé."""

    @abstractmethod
    def obtenir(self, cle: K) -> T | None:
        """Renvoie l'objet de cette clé, ou None s'il n'existe pas."""

    @abstractmethod
    def lister(self) -> list[T]:
        """Renvoie tous les objets."""


class DepotForfaits(Depot[Forfait, str]):
    """Clé : le libellé du forfait."""


class DepotUsagers(Depot[Usager, str]):
    """Clé : l'identifiant de l'usager."""


class DepotTechniciens(Depot[Technicien, str]):
    """Clé : l'identifiant du technicien."""


class DepotStations(Depot[Station, str]):
    """Clé : le nom de la station."""


class DepotVelos(Depot[Velo, str]):
    """Clé : le numéro du vélo."""

    @abstractmethod
    def par_etat(self, etat: EtatVelo) -> list[Velo]:
        """Renvoie les vélos dans cet état (ex. tous les vélos hors service)."""


class DepotCourses(ABC):
    """Une course n'a pas de clé métier : contrat spécifique."""

    @abstractmethod
    def enregistrer(self, course: Course) -> None: ...

    @abstractmethod
    def en_cours_de(self, identifiant_usager: str) -> Course | None:
        """La course démarrée de cet usager, s'il en a une."""

    @abstractmethod
    def historique_de(self, identifiant_usager: str) -> list[Course]:
        """Toutes les courses de cet usager, de la plus ancienne à la plus récente."""