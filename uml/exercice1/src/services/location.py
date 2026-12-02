"""Service de location : les cas d'utilisation de l'Usager, orchestrés dans des transactions."""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime

from models.course import ServicePaiement
from models.etats import EtatCourse
from models.parc import Borne, Station
from models.personnes import Usager
from services.unite_de_travail import FabriqueUniteDeTravail, UniteDeTravail
from services.erreurs import ErreurService

class ErreurService(Exception):
    """Une demande ne peut pas aboutir (objet inconnu, doublon…)."""


@dataclass(frozen=True)
class Recapitulatif:
    numero_velo: str
    duree_min: int
    prix: float
    etat: EtatCourse


class ServiceLocation:
    def __init__(self, unite_de_travail: FabriqueUniteDeTravail,
                 service_paiement: ServicePaiement) -> None:
        self._unite_de_travail = unite_de_travail
        self._service_paiement = service_paiement

    # ------------------------- outils internes -------------------------
    @staticmethod
    def _usager(uow: UniteDeTravail, identifiant: str) -> Usager:
        usager = uow.usagers.obtenir(identifiant)
        if usager is None:
            raise ErreurService(f"Usager inconnu : {identifiant}")
        usager.s_identifier(identifiant)
        return usager

    @staticmethod
    def _station(uow: UniteDeTravail, nom: str) -> Station:
        station = uow.stations.obtenir(nom)
        if station is None:
            raise ErreurService(f"Station inconnue : {nom}")
        return station

    @staticmethod
    def _borne(station: Station, numero: int) -> Borne:
        for borne in station.bornes:
            if borne.numero == numero:
                return borne
        raise ErreurService(f"Borne {numero} inconnue à la station {station.nom}")

    # ------------------------- cas d'utilisation -------------------------
    def creer_compte(self, identifiant: str, nom: str, prenom: str, email: str,
                     libelle_forfait: str, numero_carte_abonne: str | None = None) -> None:
        with self._unite_de_travail() as uow:
            if uow.usagers.obtenir(identifiant) is not None:
                raise ErreurService(f"L'identifiant {identifiant} est déjà utilisé.")
            forfait = uow.forfaits.obtenir(libelle_forfait)
            if forfait is None:
                raise ErreurService(f"Forfait inconnu : {libelle_forfait}")
            uow.usagers.enregistrer(Usager.creer_compte(
                identifiant, nom, prenom, email, forfait, numero_carte_abonne))
            uow.valider()

    def consulter_disponibilite(self, identifiant: str, nom_station: str) -> int:
        with self._unite_de_travail() as uow:
            usager = self._usager(uow, identifiant)
            return usager.consulter_disponibilite(self._station(uow, nom_station))

    def debloquer_velo(self, identifiant: str, numero_velo: str) -> None:
        with self._unite_de_travail() as uow:
            usager = self._usager(uow, identifiant)
            velo = uow.velos.obtenir(numero_velo)
            if velo is None:
                raise ErreurService(f"Vélo inconnu : {numero_velo}")
            course = usager.debloquer_velo(velo)          # règles métier du domaine
            uow.velos.enregistrer(velo)
            uow.courses.enregistrer(course)
            uow.valider()

    def restituer_velo(self, identifiant: str, nom_station: str, numero_borne: int,
                       date_fin: datetime | None = None) -> Recapitulatif | None:
        with self._unite_de_travail() as uow:
            usager = self._usager(uow, identifiant)
            borne = self._borne(self._station(uow, nom_station), numero_borne)
            course = usager.restituer_velo(borne, self._service_paiement, date_fin)
            if course is None:
                return None                               # vélo mal verrouillé : rien à valider
            uow.velos.enregistrer(course.velo)
            uow.courses.enregistrer(course)
            uow.valider()
            return Recapitulatif(course.velo.numero, course.duree(), course.prix, course.etat)