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
| `csv/bookworld_sales_raw.csv` | 240 ventes brutes (fourni par DataBird ; noms et prénoms synthétiques) |
| `db/bookworld_reference.db` | référentiels pays et canaux |
| books.toscrape.com | prix, stock et note des livres (scraping, pas d'API disponible) |
| api.frankfurter.dev (v1) | taux GBP → EUR journaliers de la BCE |

## Installation

Prérequis : Python 3.11 et, pour `main.py` seulement, [ngrok](https://ngrok.com/download) installé et connecté à un compte (`ngrok config add-authtoken ...`).

```bash
git clone https://github.com/GRYEG/bookworld.git bookworld_demo
cd bookworld_demo
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

La clé API est demandée dans le terminal au lancement (voir [Authentification par token](#authentification-par-token)).


## Lancement

Tout en une commande (pipeline, puis API avec son tunnel ngrok, puis navigateur) :

```bash
python scripts/main.py
```

Ou étape par étape :

```bash
python scripts/pipeline.py   # crée db/bookworld_final.db
python scripts/api.py        # API sur http://127.0.0.1:5001
```

### Ajouter une table finale (mart)

1. Déclarer la table dans `sql/schema_final.sql`.
2. Créer `sql/marts/<nom_de_la_table>.sql` contenant un `INSERT INTO <nom_de_la_table> ... SELECT ...`.

Le pipeline exécute automatiquement tous les fichiers de `sql/marts/` : aucun code Python à modifier.

## API

| Endpoint | Clé | Rôle |
|---|---|---|
| `GET /health` | non | état de l'API et de la base |
| `GET /sales-by-country?api_key=...` | oui | ventes agrégées par pays |
| `GET /sales-by-books?api_key=...` | oui | ventes agrégées par livre |

Sans clé valide, l'API répond `401`.

### Authentification par token

1. Au lancement (`api.py` ou `main.py`), le script demande la clé dans le terminal. On choisit la clé à ce moment-là : elle n'est écrite nulle part.
2. Pour ne pas la retaper à chaque fois, on peut la mettre dans un fichier `.env` à la racine du projet, créé à partir du modèle `.env.example` :
   ```
   API_KEY=ma-cle-secrete
   ```
   Ce fichier est exclu de git (`.gitignore`) : la clé n'apparaît jamais dans le code ni sur GitHub. Si `API_KEY` est vide (comme dans `.env.example`), le script demande la clé au lancement.
   L'API lit la clé au démarrage : après un changement de clé, relancer l'API.
3. Le client envoie la clé dans l'URL, paramètre `api_key` :
   ```bash
   curl "http://127.0.0.1:5001/sales-by-country?api_key=ma-cle-secrete"
   ```
   Le même lien fonctionne dans un navigateur.

| Requête | Réponse |
|---|---|
| sans `api_key` ou avec une mauvaise clé | `401 {"error": "Token manquant ou invalide"}` |
| avec la bonne clé | `200` + données JSON |
| base indisponible | `503` |

## Fichiers

| Fichier | Rôle |
|---|---|
| `scripts/pipeline.py` | extraction, transformation, chargement, puis construction des marts en SQL : une fonction par étape |
| `scripts/api.py` | API Flask |
| `scripts/main.py` | lance tout d'un coup |
| `sql/queries.sql` | toutes les requêtes SQL du projet, en version lisible : extraction, contrôles, marts |
| `sql/marts/` | marts = tables finales métier (jointures, `GROUP BY`) : un fichier `.sql` = une table du même nom, exécutés automatiquement par le pipeline |
| `sql/schema_final.sql` | schéma de la base finale (clés, contraintes) |
| `sql/schema_final.dbml` | même schéma pour [dbdiagram.io](https://dbdiagram.io) (diagramme) |
| `db/bookworld_reference.db` | référentiels pays et canaux (source) |
| `db/bookworld_final.db` | base finale, sans nom ni prénom |
| `notebooks/pipeline.ipynb` | notebook d'exploration |

## Choix principaux

- **RGPD** : les noms et prénoms sont remplacés par un `client_id` (nom + prénom + pays, pour distinguer les homonymes) avant tout chargement : ils n'atteignent jamais la base finale. C'est une pseudonymisation, justifiée par le principe de minimisation (art. 5.1.c). Le CSV brut est publié dans ce dépôt car ses noms sont synthétiques ; avec de vraies données, il resterait hors du dépôt.
- **Taux de change** : taux de référence BCE (Frankfurter v1). Pour une vente le week-end ou un jour férié, on applique le dernier taux publié (`merge_asof`). Le CA en euros est une valeur de reporting, pas le montant encaissé.
- **NL** apparaît dans les ventes mais pas dans le référentiel : ajouté sous `Unknown`. **PT** est inactif dans le référentiel, mais ses ventes sont conservées.
