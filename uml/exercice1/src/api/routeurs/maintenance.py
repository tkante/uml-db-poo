"""Routes de maintenance : les cas d'utilisation du Technicien."""
from __future__ import annotations

from typing import Annotated

from fastapi import Path, status

from api.conteneur import MaintenanceDep
from api.erreurs import reponses_erreurs
from api.identification import IdentifiantTechnicien
from api.routeurs.base import Routeur
from api.schemas import (
    EtatVeloReponse, SignalementDemande, SignalementReponse, VelosHorsServiceReponse,
)
from models.etats import EtatVelo
from api.parametres import NumeroVeloChemin


class RouteurMaintenance(Routeur):
    prefixe = "/maintenance"
    etiquette = "maintenance"

    def _declarer_routes(self) -> None:
        self.routeur.add_api_route(
            "/velos", self.consulter_etat, methods=["GET"],
            summary="État des vélos posés sur les bornes", responses=reponses_erreurs(404))
        self.routeur.add_api_route(
            "/velos/hors-service", self.velos_hors_service, methods=["GET"],
            summary="Numéros des vélos hors service", responses=reponses_erreurs(404))
        self.routeur.add_api_route(
            "/velos/{numero_velo}/signalements", self.marquer_hors_service, methods=["POST"],
            status_code=status.HTTP_201_CREATED,
            summary="Marquer un vélo hors service", responses=reponses_erreurs(404, 409))

    # ------------------------------ routes ------------------------------
    def consulter_etat(self, identifiant: IdentifiantTechnicien,
                       maintenance: MaintenanceDep) -> list[EtatVeloReponse]:
        return [EtatVeloReponse.model_validate(vue)
                for vue in maintenance.consulter_etat(identifiant)]

    def velos_hors_service(self, identifiant: IdentifiantTechnicien,
                           maintenance: MaintenanceDep) -> VelosHorsServiceReponse:
        return VelosHorsServiceReponse(velos=maintenance.velos_hors_service(identifiant))

    def marquer_hors_service(self, numero_velo: NumeroVeloChemin,
                             signalement: SignalementDemande,
                             identifiant: IdentifiantTechnicien,
                             maintenance: MaintenanceDep) -> SignalementReponse:
        maintenance.marquer_hors_service(identifiant, numero_velo, signalement.motif)
        return SignalementReponse(numero_velo=numero_velo, motif=signalement.motif,
                                  etat=EtatVelo.HORS_SERVICE)