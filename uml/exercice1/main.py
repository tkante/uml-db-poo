"""Scénario complet : reprend les diagrammes de séquence Usager et Technicien."""
from datetime import timedelta

from models.forfait import Forfait
from models.parc import Station, Velo
from models.personnes import Technicien, Usager


def service_paiement(montant: float) -> bool:
    """Simulation de l'acteur externe « Service de paiement »."""
    print(f"   [Service de paiement] prélèvement de {montant:.2f} € accepté")
    return True


# --- Mise en place du parc ---
gare = Station("Gare", "1 place de la Gare", nb_bornes=3)
for numero, borne in zip(["V001", "V002"], gare.bornes):
    borne.verrouiller(Velo(numero))

# --- Scénario Usager ---
print("1. Création du compte")
forfait = Forfait("Classique", duree_incluse_min=30, tarif_minute_supp=0.05)
awa = Usager.creer_compte("U001", "Diallo", "Awa", "awa@exemple.fr", forfait)

print("2. Identification :", "réussie" if awa.s_identifier("U001") else "échec")
print("3. Vélos disponibles à la station Gare :", awa.consulter_disponibilite(gare))

velo = gare.bornes[0].velo
course = awa.debloquer_velo(velo)
print(f"4. Vélo {velo.numero} débloqué — état : {velo.etat.name}")

print("5. Trajet de 45 minutes…")
fin = course.date_debut + timedelta(minutes=45)
course = awa.restituer_velo(gare.bornes[2], service_paiement, date_fin=fin)
print(f"6. Récapitulatif : {course.duree()} min, {course.prix:.2f} €, "
      f"course {course.etat.name}")

# --- Scénario Technicien ---
print("\n7. Le technicien s'identifie et consulte le parc")
paul = Technicien("T001", "Martin", "Paul", matricule="M42")
paul.s_identifier("T001")
for v in paul.consulter_etat([gare]):
    print(f"   - {v.numero} : {v.etat.name}")

paul.marquer_hors_service(gare.bornes[1].velo, "frein arrière défectueux")
print("8. V002 marqué hors service")
print("   Vélos disponibles :", awa.consulter_disponibilite(gare))