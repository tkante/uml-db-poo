"""Schémas Pydantic : la forme des données qui entrent dans l'API et qui en sortent."""
from __future__ import annotations

from datetime import datetime
from enum import Enum
from typing import Annotated

from pydantic import BaseModel, BeforeValidator, ConfigDict, EmailStr, Field


# ---------------------------------------------------------------------
# Bases communes
# ---------------------------------------------------------------------
class SchemaEntree(BaseModel):
    """Données reçues : on refuse tout champ inconnu et on retire les espaces superflus."""

    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True, frozen=True)


class SchemaSortie(BaseModel):
    """Données renvoyées : peuvent être construites à partir des DTO des services."""

    model_config = ConfigDict(from_attributes=True, frozen=True)


def _nom_si_enumeration(valeur: object) -> object:
    return valeur.name if isinstance(valeur, Enum) else valeur


# Un état métier (EtatVelo, EtatCourse) exposé par son nom : "DISPONIBLE", "PAYEE"…
NomEtat = Annotated[str, BeforeValidator(_nom_si_enumeration)]

# Types réutilisables, avec leurs contraintes
Identifiant = Annotated[str, Field(min_length=1, max_length=30, examples=["U001"])]
NomPersonne = Annotated[str, Field(min_length=1, max_length=100)]
NumeroVelo = Annotated[str, Field(min_length=1, max_length=20, examples=["V001"])]
NomStation = Annotated[str, Field(min_length=1, max_length=100, examples=["Gare"])]
NumeroBorne = Annotated[int, Field(ge=1, examples=[1])]


# ---------------------------------------------------------------------
# Supervision
# ---------------------------------------------------------------------
class SanteReponse(SchemaSortie):
    statut: str
    version: str


class ErreurReponse(SchemaSortie):
    code: str = Field(examples=["RESSOURCE_INTROUVABLE"])
    detail: str = Field(examples=["Vélo inconnu : V999"])


# ---------------------------------------------------------------------
# Administration
# ---------------------------------------------------------------------
class ForfaitSchema(SchemaEntree):
    libelle: str = Field(min_length=1, max_length=50, examples=["Classique"])
    duree_incluse_min: int = Field(ge=0, le=24 * 60, examples=[30])
    tarif_minute_supp: float = Field(ge=0, le=100, examples=[0.05])


class StationSchema(SchemaEntree):
    nom: NomStation
    adresse: str = Field(min_length=1, max_length=255, examples=["1 place de la Gare"])
    nb_bornes: int = Field(ge=1, le=200, examples=[3])


class VeloAjout(SchemaEntree):
    numero: NumeroVelo
    numero_borne: NumeroBorne


class TechnicienSchema(SchemaEntree):
    identifiant: Identifiant
    nom: NomPersonne
    prenom: NomPersonne
    matricule: str = Field(min_length=1, max_length=20, examples=["M42"])


# ---------------------------------------------------------------------
# Location (Usager)
# ---------------------------------------------------------------------
class CompteCreation(SchemaEntree):
    identifiant: Identifiant
    nom: NomPersonne
    prenom: NomPersonne
    email: EmailStr
    libelle_forfait: str = Field(min_length=1, max_length=50, examples=["Classique"])
    numero_carte_abonne: str | None = Field(default=None, max_length=30)


class DeblocageDemande(SchemaEntree):
    numero_velo: NumeroVelo


class RestitutionDemande(SchemaEntree):
    nom_station: NomStation
    numero_borne: NumeroBorne
    date_fin: datetime | None = Field(
        default=None, description="Pour les essais uniquement ; par défaut : l'heure du serveur."
    )


class DisponibiliteReponse(SchemaSortie):
    station: str
    velos_disponibles: int


class RecapitulatifReponse(SchemaSortie):
    numero_velo: str
    duree_min: int
    prix: float
    etat: NomEtat


# ---------------------------------------------------------------------
# Maintenance (Technicien)
# ---------------------------------------------------------------------
class SignalementDemande(SchemaEntree):
    motif: str = Field(min_length=1, max_length=255, examples=["frein arrière défectueux"])

class SignalementReponse(SchemaSortie):
    numero_velo: str
    motif: str
    etat: NomEtat

class EtatVeloReponse(SchemaSortie):
    station: str
    numero_borne: int
    numero_velo: str
    etat: NomEtat

class VelosHorsServiceReponse(SchemaSortie):
    velos: list[str]

class CourseDemarreeReponse(SchemaSortie):
    numero_velo: str
    etat: NomEtat