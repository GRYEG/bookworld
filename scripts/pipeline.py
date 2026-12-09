"""Pipeline BookWorld : CSV + SQLite + scraping + API Frankfurter -> bookworld_final.db

Lancement : python scripts/pipeline.py

Chaque étape est une fonction, et main() les enchaîne dans l'ordre.
"""

import sqlite3
import sys
import time
from pathlib import Path
import pandas as pd
import requests
from bs4 import BeautifulSoup

ROOT = Path(__file__).parent.parent  # dossier du projet
url = 'https://books.toscrape.com/'
RATINGS = {'One': 1, 'Two': 2, 'Three': 3, 'Four': 4, 'Five': 5}  # notes des livres books.toscrape.com


# 1. EXTRACTION ---------------------------------------------------------------

def extract_reference():
    """Référentiels pays et canaux actifs depuis la base SQLite."""
    conn = sqlite3.connect(ROOT / 'db' / 'bookworld_reference.db')
    countries = pd.read_sql('SELECT * FROM countries', conn)
    channels = pd.read_sql('SELECT * FROM channels WHERE is_active = 1', conn)
    conn.close()

    # NL est présent dans les ventes mais absent du référentiel : ajouté sous 'Unknown'
    countries = pd.concat([countries, pd.DataFrame({'country_code': ['NL'],
                                                    'country_name': ['Unknown']})])
    return countries, channels


def extract_sales():
    """Ventes du CSV, pseudonymisées (RGPD)."""
    sales = pd.read_csv(ROOT / 'csv' / 'base_de_donnees_bookworld.csv', sep=',')

    # Client = nom + prénom + pays (des homonymes existent dans des pays différents)
    sales['client_id'] = pd.factorize(
        sales['customer_first_name']
        + ' ' + sales['customer_last_name']
        + ' ' + sales['country_code'])[0] + 1
    sales['client_id'] = sales['client_id'].astype(str).str.zfill(3)

    # RGPD : les noms et prénoms ne sont pas conservés
    sales = sales.drop(columns=['customer_first_name', 'customer_last_name'])
    sales['order_date'] = pd.to_datetime(sales['order_date'])
    return sales


#   Scraping des détails des livres books.toscrape.com (pas d'API disponible),
#   avec une politesse time.sleep().
#   .raise_for_status() renvoie une erreur Python si la réponse n'est pas un succès (ex. 404)

def extract(book_url):
    """Scrape la page détail d'un livre."""
    link_page = requests.get(book_url, timeout=10)
    link_page.raise_for_status()
    time.sleep(0.8)
    link_soup = BeautifulSoup(link_page.content, 'html.parser')

    main = link_soup.find('div', class_='product_main')

    return {
        'book_name': main.find('h1').get_text(strip=True),
        'price_gbp': float(main.find('p', class_='price_color').get_text().replace('£', '')),
        'stock': main.find('p', class_='availability').get_text(strip=True),
        'rating': RATINGS.get(main.find('p', class_='star-rating')['class'][1]),
        'url': book_url,
    }


def scrape_books(sales):
    """Catalogue de la première page, rattaché aux book_id des ventes."""
    response = requests.get(url, timeout=10)
    response.raise_for_status()
    soup = BeautifulSoup(response.content, 'html.parser')
    main_soup = soup.find_all('li', class_='col-xs-6 col-sm-4 col-md-3 col-lg-3')

    book_links = []
    for x in main_soup:
        book_url = url + x.find('a', href=True, title=True)['href']
        book_links.append(book_url)

    books = []
    for link in book_links:
        try:
            books.append(extract(link))
        except (requests.RequestException, AttributeError) as e:
            print(f'Échec pour {link} : {e}')

    books = pd.DataFrame(books)
    books = books.merge(sales[['book_id', 'book_name']].drop_duplicates(), on='book_name')
    books['stock'] = pd.to_numeric(books['stock'].str.extract(r'(\d+)', expand=False))
    books['availability'] = books['stock'] > 0
    return books


#   API Frankfurter V1
#   Une seule source de vérité ici :
#   le taux de référence de la BCE, qui couvre les devises utilisées.
#   note :
#   Le CA en euros est donc une estimation cohérente, dans le cadre du reporting.
#   Pas le montant exact encaissé.

def get_daily_gbp_eur_rates(start, end):
    """Taux GBP→EUR quotidiens (jours ouvrés BCE) entre deux dates."""
    try:
        r = requests.get(
            f'https://api.frankfurter.dev/v1/{start:%Y-%m-%d}..{end:%Y-%m-%d}',
            params={'base': 'GBP', 'symbols': 'EUR'},
            timeout=10,
        )
        r.raise_for_status()
        rates = r.json()['rates']
    except (requests.RequestException, KeyError) as e:
        raise RuntimeError(f"Échec de l'API Frankfurter : {e}")
    return pd.DataFrame(
        [(pd.Timestamp(d), v['EUR']) for d, v in rates.items()],
        columns=['rate_date', 'gbp_eur_rate'],
    )


# 2. TRANSFORMATION -----------------------------------------------------------

def compute_revenue(sales, books, rates):
    """Ajoute à chaque vente son taux de change et son chiffre d'affaires."""
    # Pour chaque vente : dernier taux publié le jour même ou avant (week-ends, fériés)
    sales = pd.merge_asof(sales.sort_values('order_date'), rates,
                          left_on='order_date', right_on='rate_date', direction='backward')

    sales = sales.merge(books[['book_id', 'price_gbp']], on='book_id', how='left')
    sales['revenue_gbp'] = sales['quantity'] * sales['price_gbp'] * (1 - sales['discount_rate'])
    sales['revenue_eur'] = sales['revenue_gbp'] * sales['gbp_eur_rate']
    return sales


def aggro_by_country(sales, countries):
    """Indicateur métier : ventes agrégées par pays."""
    return (
        sales.merge(countries[['country_code', 'country_name']], on='country_code', how='left')
        .groupby(['country_code', 'country_name'])
        .agg(total_orders=('order_id', 'count'),
             total_customers=('client_id', 'nunique'),
             total_quantity=('quantity', 'sum'),
             total_revenue_gbp=('revenue_gbp', 'sum'),
             total_revenue_eur=('revenue_eur', 'sum'))
        .round(2)
        .reset_index()
    )

def aggro_by_books(sales):
    """Indicateur métier : ventes agrégées par livres."""
    return (
        sales.groupby(['book_id', 'book_name'])  # book_name est déjà dans les ventes (CSV)
        .agg(total_orders=('order_id', 'count'),
             total_customers=('client_id', 'nunique'),
             total_quantity=('quantity', 'sum'),
             total_revenue_gbp=('revenue_gbp', 'sum'),
             total_revenue_eur=('revenue_eur', 'sum'))
        .round(2)
        .reset_index()
    )


# 3. CHARGEMENT ---------------------------------------------------------------

def save(tables):
    """Recrée la base finale avec schema_final.sql et y écrit les tables."""
    final = sqlite3.connect(ROOT / 'db' / 'bookworld_final.db')
    final.executescript((ROOT / 'sql' / 'schema_final.sql').read_text())  # crée les tables vides
    for name, df in tables.items():
        df = df.copy()
        for col in ['order_date', 'rate_date']:  # dates au format texte YYYY-MM-DD pour SQLite
            if col in df:
                df[col] = df[col].dt.strftime('%Y-%m-%d')
        df.to_sql(name, final, if_exists='append', index=False)
    final.close()


# POINT D'ENTRÉE --------------------------------------------------------------

def main():
    countries, channels = extract_reference()
    sales = extract_sales()
    books = scrape_books(sales)
    rates = get_daily_gbp_eur_rates(sales.order_date.min() - pd.Timedelta(days=7),  # marge si 1re vente un week-end
                                    sales.order_date.max())

    sales = compute_revenue(sales, books, rates)
    sales_by_country = aggro_by_country(sales, countries)
    sales_by_books = aggro_by_books(sales)

    save({
        'countries': countries,
        'channels': channels,
        'books': books,
        'exchange_rates': rates,
        'sales': sales.drop(columns=['book_name']),  # le titre est déjà dans books
        'sales_by_country': sales_by_country,
        'sales_by_books': sales_by_books,
    })

    print('Base finale créée : db/bookworld_final.db')
    print(sales_by_country.head(5))
    print(sales_by_books.head(5))


if __name__ == '__main__':
    try:
        main()
    except Exception as e:
        print(f'Pipeline interrompu : {e}')
        sys.exit(1)  # code d'erreur : main.py sait que le pipeline a échoué
