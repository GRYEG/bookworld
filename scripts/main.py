"""Lance tout : pipeline -> API (qui lance elle-même ngrok) -> navigateur.

Lancement : python scripts/main.py   (Ctrl+C pour tout arrêter)
"""

import os
import subprocess
import sys
import time
import webbrowser
from pathlib import Path

from dotenv import load_dotenv

from api import ask_api_key, ngrok_public_url  # même dossier scripts/

ROOT = Path(__file__).parent.parent  # dossier du projet
load_dotenv(ROOT / '.env')
PYTHON = sys.executable  # le python du .venv, celui qui lance main.py

# 0. Clé API : lue dans le .env, sinon demandée ici ; l'API lancée plus bas en hérite
API_KEY = ask_api_key()

# 1. Pipeline : on ATTEND qu'il ait fini (la base doit être prête avant l'API)
subprocess.run([PYTHON, ROOT / 'scripts' / 'pipeline.py'], check=True)

# 2. API : en arrière-plan, elle tourne en continu (et lance le tunnel ngrok)
api = subprocess.Popen([PYTHON, ROOT / 'scripts' / 'api.py'])
time.sleep(2)  # le temps que l'API démarre

# 3. On ouvre la page dans le navigateur : URL publique ngrok, ou locale si ngrok est absent
url = ngrok_public_url() or 'http://127.0.0.1:5001'
webbrowser.open(f"{url}/sales-by-country?api_key={API_KEY}")
print(f'Navigateur ouvert sur : {url}  (Ctrl+C pour tout arrêter)')

# 4. On reste en vie tant que l'API tourne ; Ctrl+C arrête l'API, qui arrête ngrok
try:
    api.wait()
except KeyboardInterrupt:
    api.wait()  # Ctrl+C est aussi reçu par l'API : on attend qu'elle se ferme proprement
