from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from enum import (
    Enum, 
    auto
)

class EtatVelo(Enum):
    DISPONIBLE = auto()
    EN_COURSE = auto()
    HORS_SERVICE = auto()
    EN_REPARATION = auto()

class EtatCourse(Enum):
    DEMARREE = auto()
    TERMINEE = auto()
    EN_ATTENTE_PAIEMENT = auto()
    PAYEE = auto()
    IMPAYEE = auto()
