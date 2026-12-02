etats-velo.mmd (cycle de vie du vélo)

Location : le vélo passe de Disponible à En course quand il est débloqué, puis revient à Disponible quand il est restitué et verrouillé. S'il est mal verrouillé, il reste En course (transition réflexive vers le même état, avec affichage d'une erreur).
Maintenance : le vélo passe de Disponible à Hors service, puis En réparation, puis revient à Disponible.
Règle métier : la seule transition vers Hors service part de Disponible. Un vélo en cours de location ne peut donc pas être marqué hors service.
Activités dans les états : j'ai ajouté des entry / et des do /, par exemple do / mesurer la durée du trajet dans En course.

etats-course.mmd (cycle de vie de la course)

La course passe de Démarrée à Terminée quand le vélo est restitué et verrouillé. Le prix est calculé à l'entrée dans Terminée.
Un point de choix (<<choice>>) décide de la suite :
si le trajet ne dépasse pas le forfait inclus, la course passe directement à Payée ;
s'il le dépasse, elle passe à En attente de paiement ;
quand le Service de paiement confirme le prélèvement, la course passe à Payée.

Ajouts qui ne sont pas dans l'énoncé

L'énoncé ne parle ni de réparation, ni de retrait du parc, ni de refus de paiement. J'ai ajouté ces cas pour rendre les diagrammes complets, et je les ai signalés en commentaire en tête de chaque fichier :

dans le diagramme du vélo, l'état En réparation et la transition vélo irréparable vers l'état final ;
dans le diagramme de la course, l'état Impayée, avec les transitions prélèvement refusé et régularisation.