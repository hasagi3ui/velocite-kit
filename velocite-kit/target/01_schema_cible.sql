-- Schéma cible VéloCité (PostgreSQL 16) - module BDOE647
-- Base vide en séance 1 ; elle recevra les données migrées dans les séances suivantes.
-- Contrairement à la base legacy, les règles métier sont portées par des contraintes.

CREATE TABLE agence (
    id_agence    INTEGER      PRIMARY KEY,
    nom          VARCHAR(100) NOT NULL,
    ville        VARCHAR(60)  NOT NULL,
    code_postal  CHAR(5)      NOT NULL CHECK (code_postal ~ '^[0-9]{5}$')
);

CREATE TABLE client (
    id_client         INTEGER      PRIMARY KEY,
    nom               VARCHAR(100) NOT NULL CHECK (btrim(nom) <> ''),
    prenom            VARCHAR(100) NOT NULL CHECK (btrim(prenom) <> ''),
    email             VARCHAR(150) NOT NULL,
    telephone         CHAR(10)     CHECK (telephone ~ '^0[1-9][0-9]{8}$'),
    date_naissance    DATE         CHECK (date_naissance BETWEEN DATE '1900-01-01' AND DATE '2010-12-31'),
    date_inscription  DATE         NOT NULL,
    id_agence         INTEGER      NOT NULL REFERENCES agence (id_agence)
);
-- Unicité de l'email insensible à la casse.
CREATE UNIQUE INDEX ux_client_email ON client (lower(email));

CREATE TABLE velo (
    id_velo            INTEGER     PRIMARY KEY,
    numero_serie       VARCHAR(30) NOT NULL UNIQUE,
    modele             VARCHAR(60) NOT NULL,
    type_velo          VARCHAR(20) NOT NULL CHECK (type_velo IN ('classique', 'electrique', 'cargo')),
    date_mise_service  DATE        NOT NULL,
    id_agence          INTEGER     NOT NULL REFERENCES agence (id_agence),
    statut             VARCHAR(20) NOT NULL CHECK (statut IN ('actif', 'maintenance', 'reforme'))
);

CREATE TABLE location (
    id_location    INTEGER       PRIMARY KEY,
    id_client      INTEGER       NOT NULL REFERENCES client (id_client),
    id_velo        INTEGER       NOT NULL REFERENCES velo (id_velo),
    date_debut     TIMESTAMP     NOT NULL,
    date_fin       TIMESTAMP,
    montant        NUMERIC(8, 2) CHECK (montant >= 0),
    mode_paiement  VARCHAR(20)   NOT NULL CHECK (mode_paiement IN ('CB', 'especes', 'abonnement')),
    CONSTRAINT ck_location_dates   CHECK (date_fin IS NULL OR date_fin >= date_debut),
    CONSTRAINT ck_location_montant CHECK (date_fin IS NULL OR montant IS NOT NULL)
);

-- Table de rejets : les lignes refusées lors de la migration y seront tracées.
CREATE TABLE rejet_migration (
    id_rejet      BIGSERIAL    PRIMARY KEY,
    table_source  VARCHAR(30)  NOT NULL,
    id_source     INTEGER      NOT NULL,
    code_regle    VARCHAR(50)  NOT NULL,
    motif         TEXT         NOT NULL,
    date_rejet    TIMESTAMP    NOT NULL DEFAULT now()
);
