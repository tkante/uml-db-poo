"""Dépôts SQLAlchemy : les contrats de models/depots.py, implémentés avec une base de données."""
from __future__ import annotations

from abc import abstractmethod
from typing import Any, ClassVar, Generic, TypeVar

from sqlalchemy import select
from sqlalchemy.orm import Session

from models.course import Course
from models.depots import (
    Depot, DepotCourses, DepotForfaits, DepotStations, DepotTechniciens,
    DepotUsagers, DepotVelos,
)
from models.etats import EtatCourse, EtatVelo
from models.forfait import Forfait
from models.parc import Station, Velo
from models.personnes import Technicien, Usager
from persistence.mappers import Mappeur
from persistence.orm import (
    CourseOrm, ForfaitOrm, StationOrm, TechnicienOrm, UsagerOrm, VeloOrm,
)

T = TypeVar("T")
K = TypeVar("K")


class DepotSqlAlchemy(Depot[T, K], Generic[T, K]):
    """Squelette commun : chercher la ligne par sa clé, puis déléguer la traduction au mappeur."""

    classe_orm: ClassVar[type]
    colonne_cle: ClassVar[str]

    def __init__(self, session: Session, mappeur: Mappeur) -> None:
        self._session = session
        self._mappeur = mappeur

    # --- Les deux seules méthodes que chaque dépôt concret doit écrire ---
    @abstractmethod
    def _vers_domaine(self, orm: Any) -> T: ...

    @abstractmethod
    def _vers_orm(self, objet: T, orm: Any) -> None: ...

    # --- Le reste est commun à tous les dépôts ---
    def _ligne_par_cle(self, cle: K) -> Any | None:
        colonne = getattr(self.classe_orm, self.colonne_cle)
        return self._session.scalars(select(self.classe_orm).where(colonne == cle)).one_or_none()

    def enregistrer(self, objet: T) -> None:
        orm = self._mappeur.carte.orm_de(objet)
        if orm is None:
            orm = self._ligne_par_cle(getattr(objet, self.colonne_cle)) or self.classe_orm()
        with self._session.no_autoflush:
            self._vers_orm(objet, orm)
        self._session.add(orm)

    def obtenir(self, cle: K) -> T | None:
        orm = self._ligne_par_cle(cle)
        return None if orm is None else self._vers_domaine(orm)

    def lister(self) -> list[T]:
        colonne = getattr(self.classe_orm, self.colonne_cle)
        lignes = self._session.scalars(select(self.classe_orm).order_by(colonne))
        return [self._vers_domaine(orm) for orm in lignes]


class DepotForfaitsSql(DepotSqlAlchemy[Forfait, str], DepotForfaits):
    classe_orm = ForfaitOrm
    colonne_cle = "libelle"

    def _vers_domaine(self, orm: ForfaitOrm) -> Forfait:
        return self._mappeur.forfait_vers_domaine(orm)

    def _vers_orm(self, objet: Forfait, orm: ForfaitOrm) -> None:
        self._mappeur.forfait_vers_orm(objet, orm)


class DepotUsagersSql(DepotSqlAlchemy[Usager, str], DepotUsagers):
    classe_orm = UsagerOrm
    colonne_cle = "identifiant"

    def _vers_domaine(self, orm: UsagerOrm) -> Usager:
        return self._mappeur.usager_vers_domaine(orm)

    def _vers_orm(self, objet: Usager, orm: UsagerOrm) -> None:
        self._mappeur.usager_vers_orm(objet, orm)


class DepotTechniciensSql(DepotSqlAlchemy[Technicien, str], DepotTechniciens):
    classe_orm = TechnicienOrm
    colonne_cle = "identifiant"

    def _vers_domaine(self, orm: TechnicienOrm) -> Technicien:
        return self._mappeur.technicien_vers_domaine(orm)

    def _vers_orm(self, objet: Technicien, orm: TechnicienOrm) -> None:
        self._mappeur.technicien_vers_orm(objet, orm)


class DepotStationsSql(DepotSqlAlchemy[Station, str], DepotStations):
    classe_orm = StationOrm
    colonne_cle = "nom"

    def _vers_domaine(self, orm: StationOrm) -> Station:
        return self._mappeur.station_vers_domaine(orm)

    def _vers_orm(self, objet: Station, orm: StationOrm) -> None:
        self._mappeur.station_vers_orm(objet, orm)


class DepotVelosSql(DepotSqlAlchemy[Velo, str], DepotVelos):
    classe_orm = VeloOrm
    colonne_cle = "numero"

    def _vers_domaine(self, orm: VeloOrm) -> Velo:
        return self._mappeur.velo_vers_domaine(orm)

    def _vers_orm(self, objet: Velo, orm: VeloOrm) -> None:
        self._mappeur.velo_vers_orm(objet, orm)

    def par_etat(self, etat: EtatVelo) -> list[Velo]:
        requete = select(VeloOrm).where(VeloOrm.etat == etat).order_by(VeloOrm.numero)
        return [self._vers_domaine(orm) for orm in self._session.scalars(requete)]


class DepotCoursesSql(DepotCourses):
    def __init__(self, session: Session, mappeur: Mappeur) -> None:
        self._session = session
        self._mappeur = mappeur

    def enregistrer(self, course: Course) -> None:
        orm = self._mappeur.carte.orm_de(course) or CourseOrm()
        with self._session.no_autoflush:
            self._mappeur.course_vers_orm(course, orm)
        self._session.add(orm)

    def _requete_de(self, identifiant_usager: str):
        return (
            select(CourseOrm)
            .join(CourseOrm.usager)
            .where(UsagerOrm.identifiant == identifiant_usager)
            .order_by(CourseOrm.date_debut)
        )

    def en_cours_de(self, identifiant_usager: str) -> Course | None:
        requete = self._requete_de(identifiant_usager).where(CourseOrm.etat == EtatCourse.DEMARREE)
        orm = self._session.scalars(requete).one_or_none()
        return None if orm is None else self._mappeur.course_vers_domaine(orm)

    def historique_de(self, identifiant_usager: str) -> list[Course]:
        lignes = self._session.scalars(self._requete_de(identifiant_usager))
        return [self._mappeur.course_vers_domaine(orm) for orm in lignes] 