"""Service de maintenance : les cas d'utilisation du Technicien."""
from __future__ import annotations

from dataclasses import dataclass

from models.etats import EtatVelo
from models.personnes import Technicien
from services.erreurs import RessourceIntrouvable
from services.unite_de_travail import FabriqueUniteDeTravail, UniteDeTravail

@dataclass(frozen=True)
class EtatVeloVue:
    station: str
    numero_borne: int
    numero_velo: str
    etat: EtatVelo


class ServiceMaintenance:
    def __init__(self, unite_de_travail: FabriqueUniteDeTravail) -> None:
        self._unite_de_travail = unite_de_travail

    @staticmethod
    def _technicien(uow: UniteDeTravail, identifiant: str) -> Technicien:
        technicien = uow.techniciens.obtenir(identifiant)
        if technicien is None:
            raise RessourceIntrouvable(f"Technicien inconnu : {identifiant}")
        technicien.s_identifier(identifiant)
        return technicien

    def consulter_etat(self, identifiant: str) -> list[EtatVeloVue]:
        with self._unite_de_travail() as uow:
            technicien = self._technicien(uow, identifiant)
            stations = uow.stations.lister()
            visibles = technicien.consulter_etat(stations)       # règle métier du domaine
            return [
                EtatVeloVue(station.nom, borne.numero, borne.velo.numero, borne.velo.etat)
                for station in stations
                for borne in station.bornes
                if borne.velo in visibles
            ]

    def marquer_hors_service(self, identifiant: str, numero_velo: str, motif: str) -> None:
        with self._unite_de_travail() as uow:
            technicien = self._technicien(uow, identifiant)
            velo = uow.velos.obtenir(numero_velo)
            if velo is None:
                raise RessourceIntrouvable(f"Vélo inconnu : {numero_velo}")
            technicien.marquer_hors_service(velo, motif)          # règle métier du domaine
            uow.velos.enregistrer(velo)
            uow.techniciens.enregistrer(technicien)
            uow.valider()

    def velos_hors_service(self, identifiant: str) -> list[str]:
        with self._unite_de_travail() as uow:
            self._technicien(uow, identifiant)
            return [velo.numero for velo in uow.velos.par_etat(EtatVelo.HORS_SERVICE)]