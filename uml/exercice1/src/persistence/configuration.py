"""Lecture de config.ini et construction de l'URL de connexion."""
from __future__ import annotations

import os
from abc import ABC, abstractmethod
from collections.abc import Mapping
from configparser import ConfigParser, SectionProxy
from dataclasses import dataclass
from pathlib import Path

from sqlalchemy.engine import URL

CHEMIN_CONFIG_PAR_DEFAUT = Path("src/volumes/config/config.ini")


class ErreurConfiguration(Exception):
    """Le fichier de configuration est absent, incomplet ou incohérent."""


@dataclass(frozen=True)
class ConfigurationBase:
    url: URL
    echo: bool = False


class FabriqueUrl(ABC):
    """Contrat : transformer une section du fichier .ini en URL SQLAlchemy."""

    @abstractmethod
    def creer_url(self, section: SectionProxy) -> URL: ...


class FabriqueUrlSqlite(FabriqueUrl):
    def creer_url(self, section: SectionProxy) -> URL:
        chemin = section.get("chemin", ":memory:")
        if chemin != ":memory:":
            Path(chemin).parent.mkdir(parents=True, exist_ok=True)
        return URL.create("sqlite", database=chemin)


class FabriqueUrlPostgresql(FabriqueUrl):
    def __init__(self, environnement: Mapping[str, str] = os.environ) -> None:
        self._environnement = environnement

    def creer_url(self, section: SectionProxy) -> URL:
        variable = section.get("variable_mot_de_passe")
        if not variable:
            raise ErreurConfiguration("[postgresql] variable_mot_de_passe est obligatoire.")
        mot_de_passe = self._environnement.get(variable)
        if mot_de_passe is None:
            raise ErreurConfiguration(f"La variable d'environnement {variable} n'est pas définie.")
        try:
            return URL.create(
                "postgresql+psycopg",
                username=section["utilisateur"],
                password=mot_de_passe,
                host=section["hote"],
                port=section.getint("port", 5432),
                database=section["base"],
            )
        except KeyError as cle:
            raise ErreurConfiguration(f"[postgresql] paramètre manquant : {cle}") from None


def fabriques_par_defaut() -> dict[str, FabriqueUrl]:
    return {"sqlite": FabriqueUrlSqlite(), "postgresql": FabriqueUrlPostgresql()}


def charger_configuration(
    chemin: str | Path = CHEMIN_CONFIG_PAR_DEFAUT,
    fabriques: Mapping[str, FabriqueUrl] | None = None,
) -> ConfigurationBase:
    lecteur = ConfigParser()
    if not lecteur.read(chemin, encoding="utf-8"):
        raise ErreurConfiguration(f"Fichier de configuration introuvable : {chemin}")
    if not lecteur.has_section("base_de_donnees"):
        raise ErreurConfiguration("Section [base_de_donnees] absente.")

    moteur = lecteur.get("base_de_donnees", "moteur", fallback="").strip().lower()
    echo = lecteur.getboolean("base_de_donnees", "echo", fallback=False)

    fabriques = fabriques if fabriques is not None else fabriques_par_defaut()
    if moteur not in fabriques:
        raise ErreurConfiguration(
            f"Moteur inconnu : '{moteur}'. Valeurs possibles : {', '.join(fabriques)}."
        )
    if not lecteur.has_section(moteur):
        raise ErreurConfiguration(f"Section [{moteur}] absente.")

    return ConfigurationBase(url=fabriques[moteur].creer_url(lecteur[moteur]), echo=echo)