# BookWorld — pipeline de données et API

Projet final DataBird. Le pipeline réunit 4 sources dans une base SQLite, puis une API REST expose les ventes agrégées.

```
CSV des ventes ─┐
Référentiel SQL ┼─► pipeline.py ─► db/bookworld_final.db ─► api.py ─► JSON
Scraping livres ┤
API Frankfurter ┘
```

| Source | Contenu |
|---|---|
| `csv/base_de_donnees_bookworld.csv` | 240 ventes (fourni par DataBird, **non publié** : contient les noms des clients) |
| `db/bookworld_reference.db` | référentiels pays et canaux |
| books.toscrape.com | prix, stock et note des livres (scraping, pas d'API disponible) |
| api.frankfurter.dev (v1) | taux GBP → EUR journaliers de la BCE |

## Installation

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env        # puis choisir une clé : API_KEY=...
```

Déposer `base_de_donnees_bookworld.csv` dans le dossier `csv/`.

## Lancement

Tout en une commande (pipeline, puis API, puis tunnel ngrok, puis navigateur) :

```bash
python scripts/main.py
```

Ou étape par étape :

```bash
python scripts/pipeline.py   # crée db/bookworld_final.db
python scripts/api.py        # API sur http://127.0.0.1:5001
```

## API

| Endpoint | Clé | Rôle |
|---|---|---|
| `GET /health` | non | état de l'API et de la base |
| `GET /sales-by-country?api_key=...` | oui | ventes agrégées par pays |
| `GET /sales-by-books?api_key=...` | oui | ventes agrégées par livre |

Sans clé valide, l'API répond `401`.

## Fichiers

| Fichier | Rôle |
|---|---|
| `scripts/pipeline.py` | extraction, transformation, chargement : une fonction par étape |
| `scripts/api.py` | API Flask |
| `scripts/main.py` | lance tout d'un coup |
| `sql/schema_final.sql` | schéma de la base finale (clés, contraintes) |
| `db/bookworld_final.db` | base finale, sans nom ni prénom |
| `notebooks/pipeline.ipynb` | notebook d'exploration |

## Choix principaux

- **RGPD** : les noms et prénoms sont remplacés par un `client_id` (nom + prénom + pays, pour distinguer les homonymes) avant tout chargement. C'est une pseudonymisation, justifiée par le principe de minimisation (art. 5.1.c).
- **Taux de change** : taux de référence BCE (Frankfurter v1). Pour une vente le week-end ou un jour férié, on applique le dernier taux publié (`merge_asof`). Le CA en euros est une valeur de reporting, pas le montant encaissé.
- **NL** apparaît dans les ventes mais pas dans le référentiel : ajouté sous `Unknown`. **PT** est inactif dans le référentiel, mais ses ventes sont conservées.
