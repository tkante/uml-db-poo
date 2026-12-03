"""Parc de vélos: Station, Borne, Velo"""

from __future__ import annotations

from dataclasses import(
    InitVar,
    dataclass, 
    field
)

from models.etats import EtatVelo

from models.erreurs import RegleMetierViolee

# Transitions autorisées : traduction du diagramme d'états du vélo
TRANSITIONS_VELO: dict[EtatVelo, set[EtatVelo]] = {
    EtatVelo.DISPONIBLE: {EtatVelo.EN_COURSE, EtatVelo.HORS_SERVICE},
    EtatVelo.EN_COURSE: {EtatVelo.DISPONIBLE},
    EtatVelo.HORS_SERVICE: {EtatVelo.EN_REPARATION},
    EtatVelo.EN_REPARATION: {EtatVelo.DISPONIBLE},
}

@dataclass(eq=False)
class Velo:
    numero: str
    etat: EtatVelo = EtatVelo.DISPONIBLE
    borne: Borne | None = field(default=None, repr=False)

    def est_verrouille(self) -> bool:
        return self.borne is not None

    def deverrouiller(self) -> None:
        if self.borne is None:
            raise RegleMetierViolee(
                f"Le vélo {self.numero} n'est verrouillé sur aucune borne."
            )
        self.borne.velo = None
        self.borne = None

    def changer_etat(self, nouvel_etat: EtatVelo):
        if nouvel_etat not in TRANSITIONS_VELO[self.etat]:
            raise RegleMetierViolee(
                f"Transition interdite : {self.etat.name} -> {nouvel_etat.name}"
            )
        self.etat = nouvel_etat

@dataclass(eq=False)
class Borne:
    numero: int
    en_service: bool = True
    velo: Velo | None = None

    def est_occupee(self) -> bool:
        return self.velo is not None

    def verrouiller(self, velo: Velo) -> bool:
        if not self.en_service or self.est_occupee() or velo.est_verrouille():
            return False
        self.velo = velo
        velo.borne = self
        return True

@dataclass(eq=False)
class Station:
    nom: str
    adresse: str
    nb_bornes: InitVar[str]
    bornes: list[Borne] = field(init=False, default_factory=list)

    def __post_init__(self, nb_bornes: int) -> None:
        if nb_bornes < 1:
            raise RegleMetierViolee(
                "Une station comprend au moins une borne (1..*)."
            )
        self.bornes = [Borne(numero=i) for i in range(1, nb_bornes + 1)]

    def nb_velos_disponibles(self) -> int:
        return sum(
            1
            for borne in self.bornes
            if borne.velo is not None and borne.velo.etat is EtatVelo.DISPONIBLE
        )
