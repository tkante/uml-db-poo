from __future__ import annotations

from decimal import Decimal
from dataclasses import dataclass

from models.erreurs import RegleMetierViolee

@dataclass(frozen=True)
class Forfait:
    libelle: str
    duree_incluse_min: int
    tarif_minute_supp: float

    def __post_init__(self):
        if self.duree_incluse_min < 0:
            raise RegleMetierViolee(
                "La durée incluse ne peut pas être négative."
            )
        if self.tarif_minute_supp < 0:
            raise RegleMetierViolee(
                "Le tarif à la minute ne peut pas être négatif."
            )

    def calculer_complement(self, duree_min: int) -> float:
        minutes_supp = max(0, duree_min-self.duree_incluse_min)       
        return round(minutes_supp*self.tarif_minute_supp, 2) 

