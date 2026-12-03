"""Routes de location : les cas d'utilisation de l'Usager."""
from __future__ import annotations

from typing import Annotated

from fastapi import Path, status

from api.conteneur import LocationDep
from api.erreurs import reponses_erreurs
from api.identification import IdentifiantUsager
from api.routeurs.base import Routeur
from api.schemas import (
    CompteCreation, CourseDemarreeReponse, DeblocageDemande, DisponibiliteReponse,
    RecapitulatifReponse, RestitutionDemande,
)
from models.etats import EtatCourse
from services.erreurs import ConflitRessource
from api.parametres import NomStationChemin


class RouteurLocation(Routeur):
    etiquette = "location"

    def _declarer_routes(self) -> None:
        self.routeur.add_api_route(
            "/usagers", self.creer_compte, methods=["POST"],
            status_code=status.HTTP_201_CREATED,
            summary="Créer un compte usager", responses=reponses_erreurs(404, 409))
        self.routeur.add_api_route(
            "/stations/{nom_station}/disponibilite", self.consulter_disponibilite,
            methods=["GET"],
            summary="Nombre de vélos disponibles dans une station",
            responses=reponses_erreurs(404))
        self.routeur.add_api_route(
            "/courses", self.debloquer_velo, methods=["POST"],
            status_code=status.HTTP_201_CREATED,
            summary="Débloquer un vélo (démarre une course)",
            responses=reponses_erreurs(404, 409))
        self.routeur.add_api_route(
            "/courses/en-cours/restitution", self.restituer_velo, methods=["POST"],
            summary="Restituer le vélo de la course en cours",
            responses=reponses_erreurs(404, 409))

    # ------------------------------ routes ------------------------------
    def creer_compte(self, compte: CompteCreation, location: LocationDep) -> CompteCreation:
        location.creer_compte(
            compte.identifiant, compte.nom, compte.prenom, str(compte.email),
            compte.libelle_forfait, compte.numero_carte_abonne)
        return compte

    def consulter_disponibilite(self, nom_station: NomStationChemin,
                                identifiant: IdentifiantUsager,
                                location: LocationDep) -> DisponibiliteReponse:
        nombre = location.consulter_disponibilite(identifiant, nom_station)
        return DisponibiliteReponse(station=nom_station, velos_disponibles=nombre)

    def debloquer_velo(self, demande: DeblocageDemande, identifiant: IdentifiantUsager,
                       location: LocationDep) -> CourseDemarreeReponse:
        location.debloquer_velo(identifiant, demande.numero_velo)
        return CourseDemarreeReponse(numero_velo=demande.numero_velo, etat=EtatCourse.DEMARREE)

    def restituer_velo(self, demande: RestitutionDemande, identifiant: IdentifiantUsager,
                       location: LocationDep) -> RecapitulatifReponse:
        recapitulatif = location.restituer_velo(
            identifiant, demande.nom_station, demande.numero_borne, demande.date_fin)
        if recapitulatif is None:
            raise ConflitRessource(
                f"Le vélo n'a pas pu être verrouillé sur la borne {demande.numero_borne} "
                f"(occupée ou hors service).")
        return RecapitulatifReponse.model_validate(recapitulatif)