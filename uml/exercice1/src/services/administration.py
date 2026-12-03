"""Service d'administration : mise en place du parc et des comptes techniques."""
from __future__ import annotations

from models.forfait import Forfait
from models.parc import Station, Velo
from models.personnes import Technicien
from services.erreurs import ConflitRessource, RessourceIntrouvable
from services.unite_de_travail import FabriqueUniteDeTravail



class ServiceAdministration:
    def __init__(self, unite_de_travail: FabriqueUniteDeTravail) -> None:
        self._unite_de_travail = unite_de_travail

    def creer_forfait(self, libelle: str, duree_incluse_min: int, tarif_minute_supp: float) -> None:
        with self._unite_de_travail() as uow:
            if uow.forfaits.obtenir(libelle) is not None:
                raise ConflitRessource(f"Le forfait {libelle} existe déjà.")
            uow.forfaits.enregistrer(Forfait(libelle, duree_incluse_min, tarif_minute_supp))
            uow.valider()

    def creer_station(self, nom: str, adresse: str, nb_bornes: int) -> None:
        with self._unite_de_travail() as uow:
            if uow.stations.obtenir(nom) is not None:
                raise ConflitRessource(f"La station {nom} existe déjà.")
            uow.stations.enregistrer(Station(nom, adresse, nb_bornes=nb_bornes))
            uow.valider()

    def ajouter_velo(self, numero: str, nom_station: str, numero_borne: int) -> None:
        with self._unite_de_travail() as uow:
            if uow.velos.obtenir(numero) is not None:
                raise ConflitRessource(f"Le vélo {numero} existe déjà.")
            station = uow.stations.obtenir(nom_station)
            if station is None:
                raise RessourceIntrouvable(f"Station inconnue : {nom_station}")
            borne = next((b for b in station.bornes if b.numero == numero_borne), None)
            if borne is None:
                raise RessourceIntrouvable(f"Borne {numero_borne} inconnue à la station {nom_station}")
            velo = Velo(numero)
            if not borne.verrouiller(velo):
                raise ConflitRessource(f"La borne {numero_borne} est occupée ou hors service.")
            uow.velos.enregistrer(velo)
            uow.valider()

    def creer_technicien(self, identifiant: str, nom: str, prenom: str, matricule: str) -> None:
        with self._unite_de_travail() as uow:
            if uow.techniciens.obtenir(identifiant) is not None:
                raise ConflitRessource(f"Le technicien {identifiant} existe déjà.")
            uow.techniciens.enregistrer(Technicien(identifiant, nom, prenom, matricule=matricule))
            uow.valider()