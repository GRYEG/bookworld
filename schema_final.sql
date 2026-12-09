-- Schéma de la base finale BookWorld (bookworld_final.db)
-- RGPD : aucune donnée personnelle (noms et prénoms des clients exclus).

PRAGMA foreign_keys = ON;

DROP TABLE IF EXISTS sales_by_books;
DROP TABLE IF EXISTS sales_by_country;
DROP TABLE IF EXISTS sales;
DROP TABLE IF EXISTS exchange_rates;
DROP TABLE IF EXISTS books;
DROP TABLE IF EXISTS channels;
DROP TABLE IF EXISTS countries;

-- Référentiel pays (bookworld_reference.db), complété par les codes inconnus ('Unknown')
CREATE TABLE countries (
    country_code  TEXT PRIMARY KEY CHECK (length(country_code) = 2),
    country_name  TEXT NOT NULL,
    currency_code TEXT,
    vat_rate      REAL,
    region        TEXT,
    is_active     INTEGER);

-- Référentiel canaux de vente (canaux actifs)
CREATE TABLE channels (
    channel_code         TEXT PRIMARY KEY,
    channel_name         TEXT NOT NULL,
    acquisition_cost_gbp REAL,
    channel_group        TEXT,
    is_active            INTEGER);

-- Catalogue scrapé sur books.toscrape.com (première page)
CREATE TABLE books (
    book_id   TEXT PRIMARY KEY,
    book_name TEXT NOT NULL,
    price_gbp REAL NOT NULL CHECK (price_gbp >= 0),
    stock     INTEGER,
    rating    INTEGER CHECK (rating BETWEEN 1 AND 5),
    url       TEXT,
    availability INTEGER);            -- 1 si en stock, 0 sinon

-- Taux de change GBP -> EUR journaliers (API Frankfurter, jours ouvrés BCE)
CREATE TABLE exchange_rates (
    rate_date    TEXT PRIMARY KEY,  -- YYYY-MM-DD
    gbp_eur_rate REAL NOT NULL);

-- Ventes nettoyées et enrichies
CREATE TABLE sales (
    order_id      TEXT PRIMARY KEY,
    order_date    TEXT NOT NULL,    -- YYYY-MM-DD
    client_id     TEXT,             -- identifiant pseudonymisé (nom + prénom + pays), noms supprimés
    book_id       TEXT NOT NULL REFERENCES books(book_id),
    country_code  TEXT NOT NULL REFERENCES countries(country_code),
    channel_code  TEXT NOT NULL REFERENCES channels(channel_code),
    quantity      INTEGER NOT NULL CHECK (quantity > 0),
    discount_rate REAL NOT NULL CHECK (discount_rate >= 0 AND discount_rate < 1),
    price_gbp     REAL,             -- prix unitaire scrapé
    rate_date     TEXT REFERENCES exchange_rates(rate_date),  -- taux appliqué
    gbp_eur_rate  REAL,
    revenue_gbp   REAL,             -- quantity * price_gbp * (1 - discount_rate)
    revenue_eur   REAL              -- revenue_gbp * gbp_eur_rate
);


-- Indicateur exposé par l'API : ventes agrégées par pays
CREATE TABLE sales_by_country (
    country_code      TEXT PRIMARY KEY REFERENCES countries(country_code),
    country_name      TEXT NOT NULL,
    total_orders      INTEGER NOT NULL,
    total_customers   INTEGER,
    total_quantity    INTEGER NOT NULL,
    total_revenue_gbp REAL,
    total_revenue_eur REAL);

CREATE TABLE sales_by_books (
    book_id      TEXT PRIMARY KEY REFERENCES books(book_id),
    book_name      TEXT NOT NULL,
    total_orders      INTEGER NOT NULL,
    total_customers   INTEGER,
    total_quantity    INTEGER NOT NULL,
    total_revenue_gbp REAL,
    total_revenue_eur REAL);
