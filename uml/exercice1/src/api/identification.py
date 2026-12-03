"""Identification de l'appelant (version simplifiée, sans mot de passe)."""
from __future__ import annotations

from typing import Annotated

from fastapi import Header

# L'appelant indique qui il est dans un en-tête HTTP.
# Dans une vraie application, on lirait ici un jeton signé (OAuth2 / JWT).
IdentifiantUsager = Annotated[
    str,
    Header(alias="X-Identifiant-Usager", min_length=1, max_length=30,
           description="Identifiant de l'usager qui fait la demande", examples=["U001"]),
]

IdentifiantTechnicien = Annotated[
    str,
    Header(alias="X-Identifiant-Technicien", min_length=1, max_length=30,
           description="Identifiant du technicien qui fait la demande", examples=["T001"]),
]