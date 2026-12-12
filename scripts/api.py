"""API REST BookWorld : expose les ventes agrégées par pays de la base finale.

Lancement :
    python scripts/api.py      (lance aussi le tunnel ngrok, si ngrok est installé)

Endpoints :
    GET /health            -> état de l'API et de la base (sans token)
    GET /sales-by-country  -> ventes agrégées par pays (token obligatoire)

Authentification : dans l'URL  ?api_key=<clé>
La clé est lue dans la variable d'environnement API_KEY (ou le fichier .env, voir .env.example).
Si elle n'est pas définie, elle est demandée dans le terminal au lancement.
"""

import atexit
import os
import sqlite3
import subprocess
import time
from pathlib import Path

import pandas as pd
import requests
from dotenv import load_dotenv
from flask import Flask, jsonify, request

ROOT = Path(__file__).parent.parent  # dossier du projet
DB_PATH = ROOT / 'db' / 'bookworld_final.db'

PLACEHOLDER_KEY = 'change-moi'  # valeur d'exemple de .env.example : jamais acceptée comme clé

# La clé n'est jamais écrite dans le code : variable d'environnement, fichier .env (exclu de git)
# ou saisie dans le terminal au lancement (voir ask_api_key)
load_dotenv(ROOT / '.env')
API_TOKEN = os.environ.get('API_KEY')
if API_TOKEN == PLACEHOLDER_KEY:
    API_TOKEN = None


def ask_api_key():
    """Renvoie la clé API : celle de l'environnement / du .env, sinon demandée dans le terminal.

    La clé saisie est placée dans os.environ : les processus lancés ensuite (l'API lancée
    par main.py) en héritent, sans qu'elle soit écrite nulle part.
    """
    key = os.environ.get('API_KEY')
    while not key or key == PLACEHOLDER_KEY:
        key = input('Clé API : ').strip()
    os.environ['API_KEY'] = key
    return key


app = Flask(__name__)
app.json.sort_keys = False      # garde l'ordre des colonnes de la table
app.json.ensure_ascii = False   # affiche « é » et non « é »
app.json.compact = False        # JSON indenté, lisible dans le navigateur


def ngrok_public_url(attempts=10):
    """URL publique du tunnel ngrok, lue sur son tableau de bord local (port 4040), ou None."""
    for _ in range(attempts):  # ngrok met une ou deux secondes à ouvrir le tunnel
        try:
            tunnels = requests.get('http://127.0.0.1:4040/api/tunnels', timeout=1).json()['tunnels']
            if tunnels:
                return tunnels[0]['public_url']
        except requests.RequestException:
            pass  # ngrok pas encore prêt (ou absent)
        time.sleep(1)
    return None


def check_token():
    """Renvoie une erreur 401 si le token est absent ou faux, sinon None."""
    if not API_TOKEN:  # sécurité : sans token configuré, personne n'accède aux données
        return jsonify({'error': "API_KEY non configurée sur le serveur"}), 500
    # Token passé dans l'URL : ?api_key=...
    sent = request.args.get('api_key')
    if sent != API_TOKEN:
        return jsonify({'error': 'Token manquant ou invalide'}), 401
    return None


@app.route('/health', methods=['GET'])
def health():
    """Indique si l'API fonctionne et si la base finale est accessible."""
    try:
        conn = sqlite3.connect(f'file:{DB_PATH}?mode=ro', uri=True)  # lecture seule
        conn.execute('SELECT 1 FROM sales_by_country LIMIT 1')
        conn.close()
        return jsonify({'status': 'ok', 'database': 'ok'})
    except sqlite3.Error as e:
        return jsonify({'status': 'error', 'database': str(e)}), 503


@app.route('/sales-by-country', methods=['GET'])
def sales_by_country():
    """Renvoie les ventes agrégées par pays, triées par CA en euros."""
    error = check_token()
    if error:
        return error

    try:
        conn = sqlite3.connect(f'file:{DB_PATH}?mode=ro', uri=True)  # lecture seule
        df = pd.read_sql('select * from sales_by_country order by total_revenue_eur desc', conn)
        conn.close()
    except (sqlite3.Error, pd.errors.DatabaseError) as e:
        return jsonify({'error': f'Base de données indisponible : {e}'}), 503

    return jsonify(df.to_dict(orient='records'))

@app.route('/sales-by-books', methods=['GET'])
def sales_by_books():
    """Renvoie les ventes agrégées par références de livres, triées par CA en euros."""
    error = check_token()
    if error:
        return error

    try:
        conn = sqlite3.connect(f'file:{DB_PATH}?mode=ro', uri=True)
        df = pd.read_sql('select * from sales_by_books order by total_revenue_eur desc', conn)
        conn.close()
    except (sqlite3.Error, pd.errors.DatabaseError) as e:
        return jsonify({'error': f'Base de données indisponible : {e}'}), 503

    return jsonify(df.to_dict(orient='records'))

if __name__ == '__main__':
    API_TOKEN = ask_api_key()

    # Tunnel ngrok : rend l'API accessible depuis Internet (URL publique sur http://127.0.0.1:4040).
    try:
        ngrok = subprocess.Popen(['ngrok', 'http', '5001'], stdout=subprocess.DEVNULL)
        atexit.register(ngrok.terminate)  # ngrok s'arrête en même temps que l'API
        print(f"API publique : {ngrok_public_url() or 'tunnel indisponible (voir http://127.0.0.1:4040)'}")
    except FileNotFoundError:
        print("ngrok n'est pas installé : API accessible en local seulement")

    # debug=False : l'API est exposée sur Internet via ngrok, le mode debug de Flask
    # (console de débogage interactive) ne doit jamais l'être.
    app.run(debug=False, port=5001)  # 5000 est occupé par AirPlay sur macOS
