"""Réglages du serveur HTTP, lus dans la section [api] de config.ini."""
from __future__ import annotations

import os
from configparser import ConfigParser
from dataclasses import dataclass
from pathlib import Path

from persistence.configuration import CHEMIN_CONFIG_PAR_DEFAUT, ErreurConfiguration


@dataclass(frozen=True)
class ConfigurationServeur:
    hote: str = "127.0.0.1"
    port: int = 8000
    rechargement: bool = False


def charger_configuration_serveur(chemin: str | Path | None = None) -> ConfigurationServeur:
    chemin = chemin or os.environ.get("VELOS_CONFIG", CHEMIN_CONFIG_PAR_DEFAUT)
    lecteur = ConfigParser()
    if not lecteur.read(chemin, encoding="utf-8"):
        raise ErreurConfiguration(f"Fichier de configuration introuvable : {chemin}")
    if not lecteur.has_section("api"):
        return ConfigurationServeur()            # valeurs par défaut
    section = lecteur["api"]
    defauts = ConfigurationServeur()
    return ConfigurationServeur(
        hote=section.get("hote", defauts.hote),
        port=section.getint("port", defauts.port),
        rechargement=section.getboolean("rechargement", defauts.rechargement),
    )