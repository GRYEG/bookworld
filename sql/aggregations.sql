-- Agrégations de la base finale BookWorld (bookworld_final.db)
-- Exécuté par pipeline.py, une fois les tables sources chargées (countries, books, sales...).
-- Le chiffre d'affaires par vente (revenue_gbp, revenue_eur) est déjà calculé dans sales.


-- Ventes agrégées par pays : l'indicateur exposé par l'API (/sales-by-country)
INSERT INTO sales_by_country (
    country_code, country_name,
    total_orders, total_customers, total_quantity,
    total_revenue_gbp, total_revenue_eur
)
SELECT
    s.country_code,
    c.country_name,                                  -- enrichissement : nom du pays
    COUNT(s.order_id)              AS total_orders,
    COUNT(DISTINCT s.client_id)    AS total_customers,  -- un client peut commander plusieurs fois
    SUM(s.quantity)                AS total_quantity,
    ROUND(SUM(s.revenue_gbp), 2)   AS total_revenue_gbp,
    ROUND(SUM(s.revenue_eur), 2)   AS total_revenue_eur
FROM sales AS s
JOIN countries AS c ON c.country_code = s.country_code
GROUP BY s.country_code, c.country_name;


-- Ventes agrégées par livre (/sales-by-books)
INSERT INTO sales_by_books (
    book_id, book_name,
    total_orders, total_customers, total_quantity,
    total_revenue_gbp, total_revenue_eur
)
SELECT
    s.book_id,
    b.book_name,                                     -- enrichissement : titre scrapé
    COUNT(s.order_id)              AS total_orders,
    COUNT(DISTINCT s.client_id)    AS total_customers,
    SUM(s.quantity)                AS total_quantity,
    ROUND(SUM(s.revenue_gbp), 2)   AS total_revenue_gbp,
    ROUND(SUM(s.revenue_eur), 2)   AS total_revenue_eur
FROM sales AS s
JOIN books AS b ON b.book_id = s.book_id
GROUP BY s.book_id, b.book_name;
