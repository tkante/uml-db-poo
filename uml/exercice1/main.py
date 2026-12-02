"""Point d'entrée : assemble les couches, puis rejoue le scénario des diagrammes de séquence."""
from __future__ import annotations

import argparse
from datetime import datetime, timedelta

from persistence.configuration import CHEMIN_CONFIG_PAR_DEFAUT, charger_configuration
from persistence.database import Database
from persistence.schema import creer_schema, reinitialiser_schema
from persistence.unite_de_travail_sqlalchemy import UniteDeTravailSqlAlchemy
from services.administration import ServiceAdministration
from services.erreurs import ErreurService
from services.location import ServiceLocation
from services.maintenance import ServiceMaintenance


def service_paiement(montant: float) -> bool:
    """Simulation de l'acteur externe « Service de paiement »."""
    print(f"      [Service de paiement] prélèvement de {montant:.2f} € accepté")
    return True


def etape(description: str, action) -> None:
    """Exécute une action et affiche son résultat, ou la raison du refus."""
    try:
        resultat = action()
    except (ErreurService, ValueError, PermissionError) as erreur:
        print(f"  ✘ {description} → refusé : {erreur}")
    else:
        suite = "" if resultat is None else f" → {resultat}"
        print(f"  ✔ {description}{suite}")


def main(arguments: list[str] | None = None) -> None:
    lecteur = argparse.ArgumentParser(description="Démonstration du système de vélos")
    lecteur.add_argument("--config", default=CHEMIN_CONFIG_PAR_DEFAUT,
                         help="chemin du fichier config.ini")
    lecteur.add_argument("--reinitialiser", action="store_true",
                         help="SUPPRIME toutes les données puis recrée les tables")
    options = lecteur.parse_args(arguments)

    # --- Assemblage des couches : le seul endroit qui connaît toutes les implémentations ---
    configuration = charger_configuration(options.config)
    database = Database.depuis_configuration(configuration)
    if options.reinitialiser:
        reinitialiser_schema(database)
    else:
        creer_schema(database)

    def nouvelle_unite_de_travail() -> UniteDeTravailSqlAlchemy:
        return UniteDeTravailSqlAlchemy(database)

    administration = ServiceAdministration(nouvelle_unite_de_travail)
    location = ServiceLocation(nouvelle_unite_de_travail, service_paiement)
    maintenance = ServiceMaintenance(nouvelle_unite_de_travail)

    print(f"Base de données : {configuration.url}")

    print("\n--- Mise en place du parc ---")
    etape("Forfait Classique (30 min inclus)", lambda: administration.creer_forfait("Classique", 30, 0.05))
    etape("Station Gare (3 bornes)", lambda: administration.creer_station("Gare", "1 place de la Gare", 3))
    etape("Vélo V001 sur la borne 1", lambda: administration.ajouter_velo("V001", "Gare", 1))
    etape("Vélo V002 sur la borne 2", lambda: administration.ajouter_velo("V002", "Gare", 2))
    etape("Technicien T001", lambda: administration.creer_technicien("T001", "Martin", "Paul", "M42"))

    print("\n--- Scénario Usager ---")
    etape("1. Créer le compte U001",
          lambda: location.creer_compte("U001", "Diallo", "Awa", "awa@exemple.fr", "Classique"))
    etape("2. Vélos disponibles à la Gare", lambda: location.consulter_disponibilite("U001", "Gare"))
    etape("3. Débloquer V001", lambda: location.debloquer_velo("U001", "V001"))

    def restituer():
        recap = location.restituer_velo("U001", "Gare", 3,
                                        date_fin=datetime.now() + timedelta(minutes=45))
        if recap is None:
            return "vélo mal verrouillé"
        return f"{recap.duree_min} min, {recap.prix:.2f} €, course {recap.etat.name}"

    etape("4. Restituer V001 sur la borne 3 après 45 min", restituer)

    print("\n--- Scénario Technicien ---")
    etape("5. État du parc", lambda: ", ".join(
        f"{v.numero_velo} (borne {v.numero_borne}) : {v.etat.name}"
        for v in maintenance.consulter_etat("T001")))
    etape("6. Marquer V002 hors service",
          lambda: maintenance.marquer_hors_service("T001", "V002", "frein arrière défectueux"))
    etape("7. Vélos hors service", lambda: maintenance.velos_hors_service("T001"))
    etape("8. Vélos disponibles à la Gare", lambda: location.consulter_disponibilite("U001", "Gare"))


if __name__ == "__main__":
    main()