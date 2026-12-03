"""Routes d'administration : mise en place du parc et des comptes techniques."""
from __future__ import annotations

from typing import Annotated

from fastapi import Path, status

from api.conteneur import AdministrationDep
from api.erreurs import reponses_erreurs
from api.routeurs.base import Routeur
from api.schemas import ForfaitSchema, StationSchema, TechnicienSchema, VeloAjout
from api.parametres import NomStationChemin



class RouteurAdministration(Routeur):
    prefixe = "/administration"
    etiquette = "administration"

    def _declarer_routes(self) -> None:
        creation = {"methods": ["POST"], "status_code": status.HTTP_201_CREATED}
        self.routeur.add_api_route(
            "/forfaits", self.creer_forfait, **creation,
            summary="Créer un forfait", responses=reponses_erreurs(409))
        self.routeur.add_api_route(
            "/stations", self.creer_station, **creation,
            summary="Créer une station et ses bornes", responses=reponses_erreurs(409))
        self.routeur.add_api_route(
            "/stations/{nom_station}/velos", self.ajouter_velo, **creation,
            summary="Poser un nouveau vélo sur une borne", responses=reponses_erreurs(404, 409))
        self.routeur.add_api_route(
            "/techniciens", self.creer_technicien, **creation,
            summary="Créer un compte technicien", responses=reponses_erreurs(409))

    # ------------------------------ routes ------------------------------
    def creer_forfait(self, forfait: ForfaitSchema,
                      administration: AdministrationDep) -> ForfaitSchema:
        administration.creer_forfait(
            forfait.libelle, forfait.duree_incluse_min, forfait.tarif_minute_supp)
        return forfait

    def creer_station(self, station: StationSchema,
                      administration: AdministrationDep) -> StationSchema:
        administration.creer_station(station.nom, station.adresse, station.nb_bornes)
        return station

    def ajouter_velo(self, nom_station: NomStationChemin, velo: VeloAjout,
                     administration: AdministrationDep) -> VeloAjout:
        administration.ajouter_velo(velo.numero, nom_station, velo.numero_borne)
        return velo

    def creer_technicien(self, technicien: TechnicienSchema,
                         administration: AdministrationDep) -> TechnicienSchema:
        administration.creer_technicien(
            technicien.identifiant, technicien.nom, technicien.prenom, technicien.matricule)
        return technicien