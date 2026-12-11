-- Exécuté par pipeline.py (fonction build_marts), une fois les tables sources chargées.
-- Le chiffre d'affaires par vente (revenue_gbp, revenue_eur) est déjà calculé dans sales.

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
