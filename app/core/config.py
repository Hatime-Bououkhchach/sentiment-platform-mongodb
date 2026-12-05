# app/core/config.py
import os
from pathlib import Path
from dotenv import load_dotenv

# Localise la racine du projet (sentiment-platform/) et charge .env
BASE_DIR = Path(__file__).resolve().parent.parent.parent
ENV_PATH = BASE_DIR / ".env"
load_dotenv(dotenv_path=ENV_PATH)

MONGO_URI: str = os.getenv("MONGO_URI", "").strip()
MONGO_DB_NAME: str = os.getenv("MONGO_DB_NAME", "sentiment_db").strip()


def valider_configuration() -> None:
    """Vérifie que les variables d'environnement MongoDB sont bien renseignées."""
    if not MONGO_URI or "<username>" in MONGO_URI or "<password>" in MONGO_URI:
        raise ValueError(
            "❌ MONGO_URI non configuré ! Vérifie ton fichier '.env'."
        )
