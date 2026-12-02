# Modèle physique des données (MPD) — Vélos en libre-service

## Livrables

| Fichier | Contenu |
| --- | --- |
| `schema.sql` | Le MPD proprement dit : script de création des tables pour PostgreSQL (types, contraintes, index). |
| [`schema.mmd`](schema.mmd) | Vue graphique des tables et de leurs liens (`erDiagram` Mermaid). |

> ⚠️ **À vérifier**
>
> - `schema.sql` est absent du dépôt : il faut l'ajouter à côté de ce fichier.
> - Le script aurait été exécuté sur PostgreSQL 16 (création des tables, parcours complet enregistré, données incohérentes refusées). Ce test n'est pas reproductible tant que le script manque.
> - Le rendu du diagramme Mermaid n'a pas été vérifié visuellement.

## Place du MPD dans la démarche Merise

| Niveau | Question | Dans ce projet |
| --- | --- | --- |
| MCD (conceptuel) | Quelles données ? | Le diagramme de classes ([classe.mmd](classe.mmd)) joue ce rôle. |
| MLD (logique) | Quelles tables, quelles clés ? | Le schéma relationnel ci-dessous. |
| MPD (physique) | Comment les créer dans un SGBD précis ? | `schema.sql` : types, contraintes et index propres à PostgreSQL. |

## Schéma relationnel (MLD)

Notation : clé primaire en **gras**, `#` devant une clé étrangère.

- FORFAIT (**id_forfait**, libelle, duree_incluse_min, tarif_minute_supp)
- PERSONNE (**id_personne**, identifiant, nom, prenom)
- USAGER (**#id_personne**, email, numero_carte_abonne, #id_forfait)
- TECHNICIEN (**#id_personne**, matricule)
- STATION (**id_station**, nom, adresse)
- BORNE (**id_borne**, #id_station, numero, en_service)
- VELO (**id_velo**, numero, etat, #id_borne)
- COURSE (**id_course**, #id_usager, #id_velo, #id_borne_depart, #id_borne_arrivee, date_debut, date_fin, prix, etat)
- PAIEMENT (**id_paiement**, #id_course, montant, date_paiement, confirme)
- SIGNALEMENT (**id_signalement**, #id_technicien, #id_velo, motif, date_signalement)

## Lecture du diagramme [schema.mmd](schema.mmd)

### Comment lire le diagramme

Chaque bloc est une table, et chaque ligne du bloc une colonne : type, nom, puis éventuellement un marqueur et une précision entre guillemets.

| Marqueur | Signification |
| --- | --- |
| `PK` | Clé primaire |
| `FK` | Clé étrangère |
| `UK` | Contrainte d'unicité |

Chaque extrémité d'un lien indique combien de lignes de la table de ce côté peuvent correspondre à une ligne de l'autre table :

| Symbole | Cardinalité |
| --- | --- |
| `\|\|` | Exactement un |
| `o\|` ou `\|o` | Zéro ou un |
| `o{` | Zéro, un ou plusieurs |
| `\|{` | Un ou plusieurs |

Exemple : `STATION ||--|{ BORNE` se lit « une borne appartient à exactement une station, et une station comprend une ou plusieurs bornes ».

### Les tables

- **FORFAIT** : un forfait a un libellé unique, une durée incluse en minutes (positive ou nulle) et un tarif par minute supplémentaire (`NUMERIC(6,2)`, positif ou nul).
- **PERSONNE** : une personne a un identifiant unique, un nom et un prénom, tous obligatoires.
- **USAGER** : un usager est une personne. Sa clé `id_personne` est à la fois sa clé primaire et une clé étrangère vers `PERSONNE`. Il a un e-mail unique et obligatoire, un numéro de carte d'abonné unique mais facultatif, et souscrit obligatoirement un forfait.
- **TECHNICIEN** : un technicien est une personne, avec la même clé partagée. Il a un matricule unique et obligatoire.
- **STATION** : une station a un nom unique et une adresse, tous deux obligatoires.
- **BORNE** : une borne appartient obligatoirement à une station ; si la station est supprimée, ses bornes le sont aussi (`ON DELETE CASCADE`). Son numéro est unique au sein de sa station. Elle est en service par défaut.
- **VELO** : un vélo a un numéro unique et un état limité à 4 valeurs. Il est accroché à au plus une borne ; `id_borne` est unique (une borne ne tient qu'un vélo) et vide quand le vélo est en course.
- **COURSE** : une course relie obligatoirement un usager, un vélo et une borne de départ. La borne d'arrivée et la date de fin restent vides tant que la course est `DEMARREE`. Le prix (`NUMERIC(8,2)`) est positif ou nul, l'état limité à 5 valeurs.
- **PAIEMENT** : un paiement se rapporte à exactement une course ; `id_course` est unique (au plus un paiement par course) et le paiement disparaît avec la course (`ON DELETE CASCADE`). Le montant est strictement positif ; le paiement n'est pas confirmé par défaut.
- **SIGNALEMENT** : un signalement relie obligatoirement un technicien et un vélo, avec un motif et une date obligatoires.

### Les liens

| Lien | Lecture |
| --- | --- |
| `PERSONNE \|\|--o\| USAGER` | Une personne est au plus un usager ; un usager est exactement une personne. |
| `PERSONNE \|\|--o\| TECHNICIEN` | Une personne est au plus un technicien ; un technicien est exactement une personne. |
| `FORFAIT \|\|--o{ USAGER` | Un forfait est souscrit par zéro, un ou plusieurs usagers ; un usager souscrit exactement un forfait. |
| `STATION \|\|--\|{ BORNE` | Une station comprend une ou plusieurs bornes ; une borne appartient à exactement une station. |
| `BORNE \|o--o\| VELO` | Une borne verrouille au plus un vélo ; un vélo est verrouillé sur au plus une borne. |
| `USAGER \|\|--o{ COURSE` | Un usager effectue zéro, une ou plusieurs courses ; une course est effectuée par exactement un usager. |
| `VELO \|\|--o{ COURSE` | Un vélo est concerné par zéro, une ou plusieurs courses ; une course concerne exactement un vélo. |
| `BORNE \|\|--o{ COURSE` (départ) | Une borne est le départ de zéro, une ou plusieurs courses ; une course part d'exactement une borne. |
| `BORNE \|o--o{ COURSE` (arrivée) | Une borne est l'arrivée de zéro, une ou plusieurs courses ; une course arrive à au plus une borne (aucune tant qu'elle est en cours). |
| `COURSE \|\|--o\| PAIEMENT` | Une course donne lieu à au plus un paiement ; un paiement se rapporte à exactement une course. |
| `TECHNICIEN \|\|--o{ SIGNALEMENT` | Un technicien fait zéro, un ou plusieurs signalements ; un signalement est fait par exactement un technicien. |
| `VELO \|\|--o{ SIGNALEMENT` | Un vélo fait l'objet de zéro, un ou plusieurs signalements ; un signalement concerne exactement un vélo. |

> ⚠️ **Écart entre le diagramme et les contraintes** : `STATION ||--|{ BORNE` affirme qu'une station a **au moins une** borne. Une clé étrangère ne peut pas l'imposer : rien n'empêche en base une station sans borne. Si la règle compte, il faut la contrôler dans le code ; sinon, écrire `||--o{`.

## Règles de passage appliquées

| Cas UML | Traduction relationnelle | Exemple |
| --- | --- | --- |
| Association 1 — * | La clé étrangère va du côté « plusieurs ». | Usager 1 — * Course → `course.id_usager` |
| Association 0..1 — 0..1 | Clé étrangère déclarée `UNIQUE`. | Borne — Velo → `velo.id_borne UNIQUE` : une borne tient au plus un vélo. |
| Association porteuse d'attribut | Devient une table à part entière. | Le signalement et son motif → `SIGNALEMENT` |
| Composition | Clé étrangère `NOT NULL` + `ON DELETE CASCADE`. | Station `*--` Borne : supprimer une station supprime ses bornes. Course `*--` Paiement : la clé est aussi `UNIQUE`, donc au plus un paiement par course. |
| Héritage | Une table par classe ; la clé de la classe mère sert à la fois de clé primaire et de clé étrangère. | Personne `<\|--` Usager / Technicien |
| Énumération | Colonne texte contrainte par `CHECK (etat IN (...))`. | `EtatVelo`, `EtatCourse` |

### Alternatives écartées

- *Héritage* : une table unique avec des colonnes vides selon le type de personne, ou deux tables sans `PERSONNE` qui dupliquent `nom` et `prenom`.
- *Énumération* : une table de référence par énumération.

### Valeurs des énumérations

Reprises de [src/models/etats.py](../src/models/etats.py) :

- `EtatVelo` (4 valeurs) : `DISPONIBLE`, `EN_COURSE`, `HORS_SERVICE`, `EN_REPARATION`
- `EtatCourse` (5 valeurs) : `DEMARREE`, `TERMINEE`, `EN_ATTENTE_PAIEMENT`, `PAYEE`, `IMPAYEE`

## Règles métier imposées par la base

En plus des clés, la base refuse elle-même les situations suivantes, en écho aux diagrammes d'états ([etats.md](etats.md)) :

| Situation refusée | Mécanisme |
| --- | --- |
| Un vélo `EN_COURSE` reste accroché à une borne. | `CHECK` sur `VELO` |
| Un usager (ou un vélo) a deux courses `DEMARREE` en même temps. | Index unique partiel `WHERE etat = 'DEMARREE'` |
| Une course `DEMARREE` a déjà une date de fin, ou une course clôturée n'a pas de borne d'arrivée. | `CHECK` sur `COURSE` |
| Une durée, un tarif ou un montant est négatif. | `CHECK` (`>= 0`, `> 0` pour un montant de paiement) |

## Ce qui reste hors de la base

| Règle | Où elle est contrôlée |
| --- | --- |
| L'ordre des transitions d'états (pas de `PAYEE` → `DEMARREE`). | Code Python : `TRANSITIONS_VELO` ([parc.py](../src/models/parc.py)) et `TRANSITIONS_COURSE` ([course.py](../src/models/course.py)). En SQL, il faudrait des triggers. |
| Un vélo emprunté devait être `DISPONIBLE`. | `Usager.debloquer_velo()` ([personnes.py](../src/models/personnes.py)) |
| `est_identifie` | Non stocké : c'est un état de session, pas une donnée durable. |

## Hypothèses

Ces choix physiques ne viennent pas de l'énoncé :

- **SGBD** : PostgreSQL.
- **Types et longueurs** : `VARCHAR(100)`, `NUMERIC(8,2)`, etc.
- **Clés techniques** auto-incrémentées.
- **Montants** en `NUMERIC`, l'équivalent SQL de `Decimal`.
- **Index sur les clés étrangères** : PostgreSQL ne les crée pas automatiquement ; ils sont ajoutés pour accélérer les jointures.

> ⚠️ **Incohérence avec le code** : les montants sont en `NUMERIC` en base, mais en `float` côté Python (`Paiement.montant`, `Course.prix`). Il faudrait passer le code en `Decimal` pour aligner les deux.
