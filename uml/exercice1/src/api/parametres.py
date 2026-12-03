"""Paramètres de chemin partagés par plusieurs routeurs."""
from __future__ import annotations

from typing import Annotated

from fastapi import Path

NomStationChemin = Annotated[str, Path(min_length=1, max_length=100, examples=["Gare"])]
NumeroVeloChemin = Annotated[str, Path(min_length=1, max_length=20, examples=["V002"])]