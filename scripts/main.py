"""Lance tout : pipeline -> API -> ngrok -> navigateur.

Lancement : python scripts/main.py   (Ctrl+C pour tout arrêter)
"""

import os
import subprocess
import sys
import time
import webbrowser
from pathlib import Path

import requests
from dotenv import load_dotenv

ROOT = Path(__file__).parent.parent  # dossier du projet
load_dotenv(ROOT / '.env')
PYTHON = sys.executable  # le python du .venv, celui qui lance main.py

# 1. Pipeline : on ATTEND qu'il ait fini (la base doit être prête avant l'API)
subprocess.run([PYTHON, ROOT / 'scripts' / 'pipeline.py'], check=True)

# 2. API et ngrok : lancés en arrière-plan, ils tournent en continu
api = subprocess.Popen([PYTHON, ROOT / 'scripts' / 'api.py'])
ngrok = subprocess.Popen(['ngrok', 'http', '5001'], stdout=subprocess.DEVNULL)
time.sleep(4)  # le temps qu'ils démarrent

# 3. On demande à ngrok son adresse publique (il l'expose sur localhost:4040)
public_url = requests.get('http://127.0.0.1:4040/api/tunnels').json()['tunnels'][0]['public_url']

# 4. On ouvre la page dans le navigateur
webbrowser.open(f"{public_url}/sales-by-country?api_key={os.environ['API_KEY']}")
print(f'API publique : {public_url}  (Ctrl+C pour tout arrêter)')

# 5. On reste en vie tant que l'API tourne ; Ctrl+C arrête proprement les deux
try:
    api.wait()
except KeyboardInterrupt:
    api.terminate()
    ngrok.terminate()
