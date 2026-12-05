# app/db/indices.py
from pymongo import ASCENDING, DESCENDING, TEXT
from app.db.client import get_db
from app.schemas.comment import MONGODB_JSON_SCHEMA

COLLECTION_COMMENTS = "comments"
COLLECTION_PRODUCTS = "products"


def initialiser_collections() -> None:
    """
    Crée les collections 'comments' et 'products' dans sentiment_db
    et active la validation de schéma ($jsonSchema) côté MongoDB.
    """
    db = get_db()
    existantes = db.list_collection_names()

    if COLLECTION_COMMENTS not in existantes:
        db.create_collection(COLLECTION_COMMENTS, validator=MONGODB_JSON_SCHEMA)
        print(f"✅ Collection '{COLLECTION_COMMENTS}' créée avec validation $jsonSchema.")
    else:
        db.command({"collMod": COLLECTION_COMMENTS, "validator": MONGODB_JSON_SCHEMA})
        print(f"✅ Validation $jsonSchema mise à jour sur '{COLLECTION_COMMENTS}'.")

    if COLLECTION_PRODUCTS not in existantes:
        db.create_collection(COLLECTION_PRODUCTS)
        print(f"✅ Collection '{COLLECTION_PRODUCTS}' créée.")

    # Index unique sur comment_id pour garantir zéro doublon lors de l'import
    db[COLLECTION_COMMENTS].create_index(
        [("comment_id", ASCENDING)],
        unique=True,
        name="idx_comment_id_unique",
    )
    db[COLLECTION_PRODUCTS].create_index(
        [("product_id", ASCENDING)],
        unique=True,
        name="idx_product_id_unique",
    )
    print("✅ Index uniques 'comment_id' et 'product_id' prêts.")


def creer_index_recherche() -> None:
    """
    Crée les index simples (product_id, date, sentiment) et l'index texte (text)
    demandés à l'étape B3 (à lancer APRÈS la mesure sans index COLLSCAN).
    """
    db = get_db()
    col = db[COLLECTION_COMMENTS]

    col.create_index([("product_id", ASCENDING)], name="idx_product_id")
    col.create_index([("date", DESCENDING)], name="idx_date")
    col.create_index([("sentiment", ASCENDING)], name="idx_sentiment")
    col.create_index([("text", TEXT)], default_language="english", name="idx_text_search")
    print("✅ Index B3 créés : product_id, date, sentiment et text !")


def lister_index() -> list:
    """Retourne les noms des index présents sur la collection comments."""
    db = get_db()
    return list(db[COLLECTION_COMMENTS].index_information().keys())


if __name__ == "__main__":
    print("--- INITIALISATION DES COLLECTIONS MONGODB ---")
    initialiser_collections()
    print(f"Index actifs sur comments : {lister_index()}")
