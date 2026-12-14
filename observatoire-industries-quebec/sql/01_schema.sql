-- Observatoire des industries stratégiques du Québec
-- Schéma en étoile (SQLite). Les faits sont au grain le plus fin publié par Statistique Canada.

DROP TABLE IF EXISTS fait_ventes;
DROP TABLE IF EXISTS fait_emploi;
DROP TABLE IF EXISTS fait_pib;
DROP TABLE IF EXISTS dim_industrie;
DROP TABLE IF EXISTS dim_geo;

CREATE TABLE dim_industrie (
    code_scian        TEXT PRIMARY KEY,      -- code SCIAN tel que publié (ex. 3364, 48-49, T001)
    industrie         TEXT NOT NULL,
    secteur           TEXT NOT NULL,         -- regroupement selon les directions de la DGTSVT
    direction_dgtsvt  TEXT NOT NULL
);

CREATE TABLE dim_geo (
    geo   TEXT PRIMARY KEY,                  -- Québec, Ontario, Canada
    ordre INTEGER NOT NULL
);

-- PIB réel aux prix de base, millions de dollars enchaînés de 2017 (tableau 36-10-0402-01)
CREATE TABLE fait_pib (
    annee              INTEGER NOT NULL,
    geo                TEXT    NOT NULL REFERENCES dim_geo(geo),
    code_scian         TEXT    NOT NULL REFERENCES dim_industrie(code_scian),
    pib_reel_millions  REAL,                 -- NULL = donnée non publiée
    statut             TEXT,
    confidentiel       INTEGER NOT NULL,
    PRIMARY KEY (annee, geo, code_scian)
);

-- Emploi salarié, personnes, ensemble des salariés (tableau 14-10-0202-01)
CREATE TABLE fait_emploi (
    annee         INTEGER NOT NULL,
    geo           TEXT    NOT NULL REFERENCES dim_geo(geo),
    code_scian    TEXT    NOT NULL REFERENCES dim_industrie(code_scian),
    emplois       REAL,
    statut        TEXT,                      -- cote de qualité A à F, x = confidentiel
    confidentiel  INTEGER NOT NULL,
    PRIMARY KEY (annee, geo, code_scian)
);

-- Ventes de biens fabriqués, milliers de dollars, désaisonnalisées (tableau 16-10-0048-01)
CREATE TABLE fait_ventes (
    mois             TEXT    NOT NULL,       -- AAAA-MM-01
    geo              TEXT    NOT NULL REFERENCES dim_geo(geo),
    code_scian       TEXT    NOT NULL REFERENCES dim_industrie(code_scian),
    ventes_milliers  REAL,
    statut           TEXT,
    confidentiel     INTEGER NOT NULL,
    PRIMARY KEY (mois, geo, code_scian)
);

CREATE INDEX ix_pib_secteur    ON fait_pib (code_scian, geo, annee);
CREATE INDEX ix_emploi_secteur ON fait_emploi (code_scian, geo, annee);
CREATE INDEX ix_ventes_secteur ON fait_ventes (code_scian, geo, mois);
