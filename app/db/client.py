# app/db/client.py
from typing import Optional
import certifi
from pymongo import MongoClient
from pymongo.database import Database
from pymongo.errors import ConnectionFailure, ServerSelectionTimeoutError

from app.core.config import MONGO_URI, MONGO_DB_NAME, valider_configuration

# Instance globale unique (Pattern Singleton) pour réutiliser le pool de connexions
_CLIENT_INSTANCE: Optional[MongoClient] = None


def get_mongo_client() -> MongoClient:
    """Retourne l'instance unique de MongoClient connectée à MongoDB Atlas."""
    global _CLIENT_INSTANCE
    if _CLIENT_INSTANCE is None:
        valider_configuration()

        # Active les certificats SSL à jour (certifi) pour mongodb+srv:// sous Windows
        options = {"serverSelectionTimeoutMS": 5000}
        if MONGO_URI.startswith("mongodb+srv://"):
            options["tlsCAFile"] = certifi.where()

        _CLIENT_INSTANCE = MongoClient(MONGO_URI, **options)
    return _CLIENT_INSTANCE


def get_db() -> Database:
    """Retourne la base MongoDB cible (par défaut : sentiment_db)."""
    client = get_mongo_client()
    return client[MONGO_DB_NAME]


def tester_connexion() -> bool:
    """Envoie un ping à MongoDB pour vérifier que le cluster répond."""
    try:
        client = get_mongo_client()
        client.admin.command("ping")
        return True
    except (ConnectionFailure, ServerSelectionTimeoutError) as err:
        print(f"❌ Échec de connexion à MongoDB : {err}")
        return False


if __name__ == "__main__":
    print("--- TEST DE CONNEXION MONGODB ATLAS ---")
    if tester_connexion():
        db = get_db()
        print(f"✅ Ping MongoDB OK ! Connecté à la base : '{db.name}'")
        print(f"Collections actuelles : {db.list_collection_names()}")
