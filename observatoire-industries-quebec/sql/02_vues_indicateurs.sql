-- Vues d'analyse : indicateurs par secteur DGTSVT.
-- Note méthodologique : les dollars enchaînés ne s'additionnent pas exactement ; la somme
-- des industries d'un secteur est une approximation, usuelle pour des regroupements de ce type.

DROP VIEW IF EXISTS v_pib_secteur;
DROP VIEW IF EXISTS v_emploi_secteur;
DROP VIEW IF EXISTS v_productivite_secteur;
DROP VIEW IF EXISTS v_croissance_pib_2019_2024;
DROP VIEW IF EXISTS v_ventes_secteur_annuelles;

-- 1. PIB réel par secteur et sa part dans l'économie de la province
CREATE VIEW v_pib_secteur AS
WITH total AS (
    SELECT annee, geo, pib_reel_millions AS pib_total
    FROM fait_pib WHERE code_scian = 'T001'
)
SELECT f.annee, f.geo, d.secteur,
       SUM(f.pib_reel_millions)                       AS pib_reel_millions,
       SUM(f.pib_reel_millions) / t.pib_total         AS part_pib_province,
       COUNT(*) - COUNT(f.pib_reel_millions)          AS industries_non_publiees
FROM fait_pib f
JOIN dim_industrie d USING (code_scian)
JOIN total t USING (annee, geo)
WHERE d.secteur <> 'Total'
GROUP BY f.annee, f.geo, d.secteur;

-- 2. Emploi salarié par secteur et sa part dans l'emploi total
CREATE VIEW v_emploi_secteur AS
WITH total AS (
    SELECT annee, geo, emplois AS emplois_total
    FROM fait_emploi WHERE code_scian = '00-91N'
)
SELECT f.annee, f.geo, d.secteur,
       SUM(f.emplois)                                 AS emplois,
       SUM(f.emplois) / t.emplois_total               AS part_emploi_province,
       COUNT(*) - COUNT(f.emplois)                    AS industries_non_publiees
FROM fait_emploi f
JOIN dim_industrie d USING (code_scian)
JOIN total t USING (annee, geo)
WHERE d.secteur <> 'Total'
GROUP BY f.annee, f.geo, d.secteur;

-- 3. Productivité apparente : PIB réel par salarié (en dollars de 2017)
--    Calculée seulement quand toutes les industries du secteur sont publiées des deux côtés.
CREATE VIEW v_productivite_secteur AS
SELECT p.annee, p.geo, p.secteur,
       p.pib_reel_millions * 1e6 / e.emplois          AS pib_reel_par_salarie
FROM v_pib_secteur p
JOIN v_emploi_secteur e USING (annee, geo, secteur)
WHERE p.industries_non_publiees = 0
  AND e.industries_non_publiees = 0;

-- 4. Croissance du PIB réel depuis l'avant-pandémie (2019 -> 2024)
CREATE VIEW v_croissance_pib_2019_2024 AS
SELECT a.geo, a.secteur,
       a.pib_reel_millions                            AS pib_2019,
       b.pib_reel_millions                            AS pib_2024,
       b.pib_reel_millions / a.pib_reel_millions - 1  AS croissance_cumulee,
       POWER(b.pib_reel_millions / a.pib_reel_millions, 1.0 / 5) - 1 AS taux_annuel_moyen
FROM v_pib_secteur a
JOIN v_pib_secteur b ON b.geo = a.geo AND b.secteur = a.secteur
WHERE a.annee = 2019 AND b.annee = 2024
  AND a.industries_non_publiees = 0 AND b.industries_non_publiees = 0;

-- 5. Ventes manufacturières annuelles par secteur (années complètes, 12 mois publiés)
CREATE VIEW v_ventes_secteur_annuelles AS
SELECT CAST(substr(f.mois, 1, 4) AS INTEGER)          AS annee,
       f.geo, d.secteur,
       SUM(f.ventes_milliers) / 1000.0                AS ventes_millions,
       COUNT(f.ventes_milliers)                       AS valeurs_publiees,
       COUNT(*)                                       AS valeurs_attendues
FROM fait_ventes f
JOIN dim_industrie d USING (code_scian)
WHERE d.secteur <> 'Total'
GROUP BY annee, f.geo, d.secteur;
