"""Course et Paiement."""
from __future__ import annotations

import math
from dataclasses import dataclass, field
from datetime import datetime
from typing import Callable

from models.etats import EtatCourse
from models.parc import Borne, Velo
from models.personnes import Usager

from models.erreurs import RegleMetierViolee


# L'acteur externe « Service de paiement » : toute fonction qui reçoit
# un montant et renvoie True (prélèvement accepté) ou False (refusé).
ServicePaiement = Callable[[float], bool]

# Transitions autorisées : traduction du diagramme d'états de la course
TRANSITIONS_COURSE: dict[EtatCourse, set[EtatCourse]] = {
    EtatCourse.DEMARREE: {EtatCourse.TERMINEE},
    EtatCourse.TERMINEE: {EtatCourse.PAYEE, EtatCourse.EN_ATTENTE_PAIEMENT},
    EtatCourse.EN_ATTENTE_PAIEMENT: {EtatCourse.PAYEE, EtatCourse.IMPAYEE},
    EtatCourse.IMPAYEE: {EtatCourse.PAYEE},
    EtatCourse.PAYEE: set(),
}


@dataclass(eq=False)
class Paiement:
    montant: float
    date: datetime | None = field(default=None, init=False)
    confirme: bool = field(default=False, init=False)

    def prelever(self, service: ServicePaiement) -> bool:
        self.confirme = service(self.montant)
        self.date = datetime.now()
        return self.confirme


@dataclass(eq=False)
class Course:
    usager: Usager = field(repr=False)
    velo: Velo
    borne_depart: Borne = field(repr=False)
    date_debut: datetime = field(default_factory=datetime.now)
    date_fin: datetime | None = field(default=None, init=False)
    borne_arrivee: Borne | None = field(default=None, init=False, repr=False)
    prix: float = field(default=0.0, init=False)
    etat: EtatCourse = field(default=EtatCourse.DEMARREE, init=False)
    paiement: Paiement | None = field(default=None, init=False)

    def __post_init__(self) -> None:
        self.usager.courses.append(self)

    def _changer_etat(self, nouvel_etat: EtatCourse) -> None:
        if nouvel_etat not in TRANSITIONS_COURSE[self.etat]:
            raise RegleMetierViolee(
                f"Transition interdite : {self.etat.name} -> {nouvel_etat.name}"
            )
        self.etat = nouvel_etat

    def duree(self) -> int:
        fin = self.date_fin or datetime.now()
        return math.ceil((fin - self.date_debut).total_seconds() / 60)

    def calculer_prix(self) -> float:
        return self.usager.forfait.calculer_complement(self.duree())

    def cloturer(self, borne: Borne, date_fin: datetime | None = None) -> None:
        if borne.velo is not self.velo:
            raise RegleMetierViolee(
                "Le vélo n'est pas verrouillé sur cette borne."
            )
        self.borne_arrivee = borne
        self.date_fin = date_fin or datetime.now()
        self._changer_etat(EtatCourse.TERMINEE)
        self.prix = self.calculer_prix()
        if self.prix == 0:
            self._changer_etat(EtatCourse.PAYEE)
        else:
            self.paiement = Paiement(montant=self.prix)
            self._changer_etat(EtatCourse.EN_ATTENTE_PAIEMENT)

    def payer(self, service: ServicePaiement) -> bool:
        if self.paiement is None:
            raise RegleMetierViolee(
                "Aucun paiement à effectuer pour cette course."
            )
        if self.paiement.prelever(service):
            self._changer_etat(EtatCourse.PAYEE)
            return True
        if self.etat is EtatCourse.EN_ATTENTE_PAIEMENT:
            self._changer_etat(EtatCourse.IMPAYEE)
        return False