Un message envoyé par un acteur ou par le système est un appel. Une réponse est un retour, dessiné en pointillés. Un message que le système s'envoie à lui-même est un traitement interne.

Diagramme 1 : Usager emprunte puis restitue un vélo

Lignes de vie : Usager (acteur), Système de vélos en libre-service, Service de paiement (acteur secondaire).

Fragment alt [Usager sans compte]

Usager → Système : créerCompte(infos). L'usager demande la création de son compte.
Système → Usager : « compte créé » (retour).

Identification

Usager → Système : sIdentifier(smartphone ou carte d'abonné). L'usager s'identifie.
Système → Système : « vérifier identifiants » (traitement interne).

Fragment alt

[identifiants valides]
5. Système → Usager : « identification réussie » (retour).
[identifiants invalides]
6. Système → Usager : « erreur d'identification » (retour).

Consultation

Usager → Système : consulterDisponibilité(station). L'usager demande combien de vélos sont disponibles.
Système → Usager : « nombre de vélos disponibles » (retour).

Déblocage

Usager → Système : débloquerVélo(idVélo). L'usager demande à débloquer un vélo.
Système → Système : « vérifier état du vélo (en service) » (traitement interne).
Système → Système : « déverrouiller vélo et démarrer la course » (traitement interne).
Système → Usager : « vélo débloqué » (retour).

Note sur Usager et Système : trajet de l'usager.

Restitution

Usager → Système : restituerVélo(idVélo, idBorne). L'usager rend le vélo sur une borne.
Système → Système : « vérifier verrouillage sur la borne » (traitement interne).

Fragment alt

[vélo non verrouillé]
15. Système → Usager : « erreur : vélo mal verrouillé » (retour).
[vélo verrouillé]
16. Système → Système : « clôturer la course et calculer le prix » (traitement interne).

Fragment opt [trajet > forfait inclus], qui correspond à l'<<extend>> Prélever un complément :
17. Système → Service de paiement : prélever(compteUsager, montantComplément). Le système demande le prélèvement du complément.
18. Service de paiement → Système : « confirmation du prélèvement » (retour).

Système → Usager : « récapitulatif de la course (durée, prix) » (retour).