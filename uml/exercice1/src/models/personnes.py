"""Personnes du système : Personne (abstraite), Usager, Technicien."""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from typing import TYPE_CHECKING

from models.etats import EtatCourse, EtatVelo
from models.forfait import Forfait

from models.erreurs import RegleMetierViolee

if TYPE_CHECKING:
    from models.course import Course, ServicePaiement
    from models.parc import Borne, Station, Velo


@dataclass
class Personne:
    """Classe abstraite : on ne crée jamais une Personne directement."""
    identifiant: str
    nom: str
    prenom: str
    est_identifie: bool = field(default=False, init=False, repr=False, compare=False)

    def __post_init__(self) -> None:
        if type(self) is Personne:
            raise TypeError("Personne est abstraite : créez un Usager ou un Technicien.")

    def s_identifier(self, identifiant: str) -> bool:
        self.est_identifie = identifiant == self.identifiant
        return self.est_identifie

    def _verifier_identification(self) -> None:
        if not self.est_identifie:
            raise PermissionError(f"{self.prenom} {self.nom} doit d'abord s'identifier.")


@dataclass
class Usager(Personne):
    email: str
    forfait: Forfait
    numero_carte_abonne: str | None = None
    courses: list[Course] = field(default_factory=list, repr=False, compare=False)

    @classmethod
    def creer_compte(cls, identifiant: str, nom: str, prenom: str, email: str,
                     forfait: Forfait, numero_carte_abonne: str | None = None) -> Usager:
        return cls(identifiant, nom, prenom, email, forfait, numero_carte_abonne)

    def consulter_disponibilite(self, station: Station) -> int:
        return station.nb_velos_disponibles()

    def course_en_cours(self) -> Course | None:
        for course in self.courses:
            if course.etat is EtatCourse.DEMARREE:
                return course
        return None

    def debloquer_velo(self, velo: Velo) -> Course:
        from models.course import Course   # import local : évite l'import circulaire

        self._verifier_identification()
        if self.course_en_cours() is not None:
            raise RegleMetierViolee(
                "Une course est déjà en cours."
            )
        if velo.borne is None or velo.etat is not EtatVelo.DISPONIBLE:
            raise RegleMetierViolee(f"Le vélo {velo.numero} n'est pas disponible.")
        borne_depart = velo.borne
        velo.deverrouiller()
        velo.changer_etat(EtatVelo.EN_COURSE)
        return Course(self, velo, borne_depart)

    def restituer_velo(self, borne: Borne, service: ServicePaiement,
                       date_fin: datetime | None = None) -> Course | None:
        course = self.course_en_cours()
        if course is None:
            raise RegleMetierViolee("Aucune course en cours.")
        if not borne.verrouiller(course.velo):
            return None                                   # vélo mal verrouillé
        course.cloturer(borne, date_fin)
        course.velo.changer_etat(EtatVelo.DISPONIBLE)
        if course.etat is EtatCourse.EN_ATTENTE_PAIEMENT:
            course.payer(service)
        return course


@dataclass
class Technicien(Personne):
    matricule: str
    signalements: dict[Velo, str] = field(default_factory=dict, repr=False, compare=False)

    def consulter_etat(self, stations: list[Station]) -> list[Velo]:
        self._verifier_identification()
        return [
            borne.velo
            for station in stations
            for borne in station.bornes
            if borne.velo is not None
        ]

    def marquer_hors_service(self, velo: Velo, motif: str) -> None:
        self._verifier_identification()
        velo.changer_etat(EtatVelo.HORS_SERVICE)
        self.signalements[velo] = motif