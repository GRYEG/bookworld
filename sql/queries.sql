-- Requêtes SQL du projet BookWorld
-- Partie A : extraction depuis la base de référence (db/bookworld_reference.db), utilisées par pipeline.py
-- Partie B : contrôles sur la base finale (db/bookworld_final.db)
-- Agrégations : voir sql/sales_by_country.sql et sql/sales_by_books.sql


-- =====================================================================
-- A. EXTRACTION (bookworld_reference.db)
-- =====================================================================

-- A1. Requête avec filtre : canaux de vente actifs uniquement
--     (AFF - Affiliate Network est inactif et n'a aucune vente)
SELECT *
FROM channels
WHERE is_active = 1;

-- A2. Requête d'enrichissement : référentiel pays
--     Apporte country_name aux ventes (qui n'ont que country_code),
--     nécessaire à l'agrégation sales_by_country.
--     Pas de filtre sur is_active : PT est inactif mais a 20 ventes à conserver.
SELECT *
FROM countries;


-- =====================================================================
-- B. CONTRÔLES SUR LA BASE FINALE (bookworld_final.db)
-- =====================================================================

-- B1. Codes pays présents dans les ventes mais absents du référentiel d'origine
--     (révèle NL, ajouté sous 'Unknown' par le pipeline)
SELECT s.country_code, COUNT(*) AS nb_ventes
FROM sales s
JOIN countries c ON c.country_code = s.country_code
WHERE c.country_name = 'Unknown'
GROUP BY s.country_code;

-- B2. Ventes rattachées à un pays inactif (PT)
SELECT c.country_code, c.country_name, COUNT(*) AS nb_ventes
FROM sales s
JOIN countries c ON c.country_code = s.country_code
WHERE c.is_active = 0
GROUP BY c.country_code, c.country_name;

-- Les agrégations sales_by_country et sales_by_books (jointures + GROUP BY)
-- sont dans sql/sales_by_country.sql et sql/sales_by_books.sql, exécutés par le pipeline.
