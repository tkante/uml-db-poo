-- =====================================================================
-- Modèle physique des données (MPD) — Système de vélos en libre-service
-- SGBD cible : PostgreSQL (testé sur PostgreSQL 16)
-- Dérivé du diagramme de classes (classes-velos.mmd) et du code Python (src/models).
-- HYPOTHÈSES : types, longueurs et noms de colonnes ne sont pas fixés par l'énoncé.
-- =====================================================================

-- ---------------------------------------------------------------------
-- Offre tarifaire
-- ---------------------------------------------------------------------
CREATE TABLE forfait (
    id_forfait          INTEGER GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    libelle             VARCHAR(50)   NOT NULL UNIQUE,
    duree_incluse_min   INTEGER       NOT NULL CHECK (duree_incluse_min >= 0),
    tarif_minute_supp   NUMERIC(6, 2) NOT NULL CHECK (tarif_minute_supp >= 0)
);

-- ---------------------------------------------------------------------
-- Personnes : héritage Personne <|-- Usager / Technicien
-- Stratégie « une table par classe » : la sous-classe partage la clé du parent.
-- ---------------------------------------------------------------------
CREATE TABLE personne (
    id_personne   INTEGER GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    identifiant   VARCHAR(30)  NOT NULL UNIQUE,
    nom           VARCHAR(100) NOT NULL,
    prenom        VARCHAR(100) NOT NULL
);

CREATE TABLE usager (
    id_personne           INTEGER      PRIMARY KEY
                          REFERENCES personne (id_personne) ON DELETE CASCADE,
    email                 VARCHAR(255) NOT NULL UNIQUE,
    numero_carte_abonne   VARCHAR(30)  UNIQUE,              -- NULL si smartphone uniquement
    id_forfait            INTEGER      NOT NULL
                          REFERENCES forfait (id_forfait)     -- « souscrit » : 1
);

CREATE TABLE technicien (
    id_personne   INTEGER     PRIMARY KEY
                  REFERENCES personne (id_personne) ON DELETE CASCADE,
    matricule     VARCHAR(20) NOT NULL UNIQUE
);

-- ---------------------------------------------------------------------
-- Parc : Station *-- Borne (composition), Borne 0..1 -- 0..1 Velo
-- ---------------------------------------------------------------------
CREATE TABLE station (
    id_station   INTEGER GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    nom          VARCHAR(100) NOT NULL UNIQUE,
    adresse      VARCHAR(255) NOT NULL
);

CREATE TABLE borne (
    id_borne     INTEGER GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    id_station   INTEGER NOT NULL
                 REFERENCES station (id_station) ON DELETE CASCADE,   -- composition
    numero       INTEGER NOT NULL CHECK (numero >= 1),
    en_service   BOOLEAN NOT NULL DEFAULT TRUE,
    UNIQUE (id_station, numero)                     -- numéro unique dans sa station
);

CREATE TABLE velo (
    id_velo    INTEGER GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    numero     VARCHAR(20) NOT NULL UNIQUE,
    etat       VARCHAR(20) NOT NULL DEFAULT 'DISPONIBLE'
               CHECK (etat IN ('DISPONIBLE', 'EN_COURSE', 'HORS_SERVICE', 'EN_REPARATION')),
    id_borne   INTEGER UNIQUE                       -- UNIQUE : une borne tient au plus 1 vélo
               REFERENCES borne (id_borne) ON DELETE SET NULL,
    -- Un vélo en course n'est verrouillé sur aucune borne
    CHECK (NOT (etat = 'EN_COURSE' AND id_borne IS NOT NULL))
);

-- ---------------------------------------------------------------------
-- Course et Paiement (composition 0..1)
-- ---------------------------------------------------------------------
CREATE TABLE course (
    id_course          INTEGER GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    id_usager          INTEGER   NOT NULL REFERENCES usager (id_personne),
    id_velo            INTEGER   NOT NULL REFERENCES velo (id_velo),
    id_borne_depart    INTEGER   NOT NULL REFERENCES borne (id_borne),
    id_borne_arrivee   INTEGER            REFERENCES borne (id_borne),   -- 0..1
    date_debut         TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    date_fin           TIMESTAMP,
    prix               NUMERIC(8, 2) NOT NULL DEFAULT 0 CHECK (prix >= 0),
    etat               VARCHAR(20)   NOT NULL DEFAULT 'DEMARREE'
                       CHECK (etat IN ('DEMARREE', 'TERMINEE', 'EN_ATTENTE_PAIEMENT',
                                       'PAYEE', 'IMPAYEE')),
    CHECK (date_fin IS NULL OR date_fin >= date_debut),
    -- Une course démarrée n'a ni fin ni borne d'arrivée ; une course clôturée a les deux
    CHECK ((etat = 'DEMARREE') = (date_fin IS NULL AND id_borne_arrivee IS NULL))
);

-- Règles métier : une seule course en cours par usager et par vélo
CREATE UNIQUE INDEX ux_course_en_cours_usager ON course (id_usager) WHERE etat = 'DEMARREE';
CREATE UNIQUE INDEX ux_course_en_cours_velo   ON course (id_velo)   WHERE etat = 'DEMARREE';

CREATE TABLE paiement (
    id_paiement     INTEGER GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    id_course       INTEGER NOT NULL UNIQUE           -- UNIQUE : 0..1 paiement par course
                    REFERENCES course (id_course) ON DELETE CASCADE,   -- composition
    montant         NUMERIC(8, 2) NOT NULL CHECK (montant > 0),
    date_paiement   TIMESTAMP,
    confirme        BOOLEAN NOT NULL DEFAULT FALSE
);

-- ---------------------------------------------------------------------
-- Association porteuse d'attribut : Technicien « signale hors service » Velo (motif)
-- ---------------------------------------------------------------------
CREATE TABLE signalement (
    id_signalement     INTEGER GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    id_technicien      INTEGER      NOT NULL REFERENCES technicien (id_personne),
    id_velo            INTEGER      NOT NULL REFERENCES velo (id_velo),
    motif              VARCHAR(255) NOT NULL,
    date_signalement   TIMESTAMP    NOT NULL DEFAULT CURRENT_TIMESTAMP
);

-- ---------------------------------------------------------------------
-- Index sur les clés étrangères (PostgreSQL ne les crée pas automatiquement)
-- ---------------------------------------------------------------------
CREATE INDEX ix_usager_forfait       ON usager (id_forfait);
CREATE INDEX ix_borne_station        ON borne (id_station);
CREATE INDEX ix_course_usager        ON course (id_usager);
CREATE INDEX ix_course_velo          ON course (id_velo);
CREATE INDEX ix_course_borne_depart  ON course (id_borne_depart);
CREATE INDEX ix_course_borne_arrivee ON course (id_borne_arrivee);
CREATE INDEX ix_signalement_velo     ON signalement (id_velo);
CREATE INDEX ix_signalement_tech     ON signalement (id_technicien);