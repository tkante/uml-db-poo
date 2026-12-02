"""Dépôts en mémoire : une implémentation simple des contrats, utile pour les tests."""
from __future__ import annotations

from collections.abc import Callable
from typing import Generic, TypeVar

from models.course import Course
from models.depots import (
    Depot, DepotCourses, DepotForfaits, DepotStations, DepotTechniciens,
    DepotUsagers, DepotVelos,
)
from models.etats import EtatCourse, EtatVelo
from models.parc import Velo

T = TypeVar("T")
K = TypeVar("K")


class DepotMemoire(Depot[T, K], Generic[T, K]):
    """Implémentation générique : un dictionnaire indexé par la clé métier."""

    def __init__(self, cle: Callable[[T], K]) -> None:
        self._cle = cle
        self._objets: dict[K, T] = {}

    def enregistrer(self, objet: T) -> None:
        self._objets[self._cle(objet)] = objet

    def obtenir(self, cle: K) -> T | None:
        return self._objets.get(cle)

    def lister(self) -> list[T]:
        return list(self._objets.values())


class DepotForfaitsMemoire(DepotMemoire, DepotForfaits):
    def __init__(self) -> None:
        super().__init__(lambda forfait: forfait.libelle)


class DepotUsagersMemoire(DepotMemoire, DepotUsagers):
    def __init__(self) -> None:
        super().__init__(lambda usager: usager.identifiant)


class DepotTechniciensMemoire(DepotMemoire, DepotTechniciens):
    def __init__(self) -> None:
        super().__init__(lambda technicien: technicien.identifiant)


class DepotStationsMemoire(DepotMemoire, DepotStations):
    def __init__(self) -> None:
        super().__init__(lambda station: station.nom)


class DepotVelosMemoire(DepotMemoire, DepotVelos):
    def __init__(self) -> None:
        super().__init__(lambda velo: velo.numero)

    def par_etat(self, etat: EtatVelo) -> list[Velo]:
        return [velo for velo in self.lister() if velo.etat is etat]


class DepotCoursesMemoire(DepotCourses):
    def __init__(self) -> None:
        self._courses: list[Course] = []

    def enregistrer(self, course: Course) -> None:
        if all(c is not course for c in self._courses):
            self._courses.append(course)

    def en_cours_de(self, identifiant_usager: str) -> Course | None:
        for course in self.historique_de(identifiant_usager):
            if course.etat is EtatCourse.DEMARREE:
                return course
        return None

    def historique_de(self, identifiant_usager: str) -> list[Course]:
        courses = [c for c in self._courses if c.usager.identifiant == identifiant_usager]
        return sorted(courses, key=lambda c: c.date_debut)