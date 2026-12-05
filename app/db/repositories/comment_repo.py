# app/db/repositories/comment_repo.py
from typing import Dict, Any, List
from pymongo import UpdateOne
from pymongo.errors import WriteError

from app.db.client import get_db
from app.db.indices import COLLECTION_COMMENTS, COLLECTION_PRODUCTS


class CommentRepository:
    """Couche d'accès aux données (DAL) pour la collection MongoDB 'comments'."""

    def __init__(self):
        self.db = get_db()
        self.collection = self.db[COLLECTION_COMMENTS]
        self.products_collection = self.db[COLLECTION_PRODUCTS]

    def bulk_upsert(self, documents: List[Dict[str, Any]], batch_size: int = 500) -> Dict[str, int]:
        """
        Insère ou met à jour une liste de commentaires par lots (idempotent).
        Retourne le nombre total d'insertions et de mises à jour.
        """
        total_inseres = 0
        total_modifies = 0

        for i in range(0, len(documents), batch_size):
            lot = documents[i : i + batch_size]
            operations = [
                UpdateOne(
                    {"comment_id": doc["comment_id"]},
                    {"$set": doc},
                    upsert=True,
                )
                for doc in lot
            ]
            if operations:
                resultat = self.collection.bulk_write(operations, ordered=False)
                total_inseres += resultat.upserted_count
                total_modifies += resultat.modified_count

        return {"inseres": total_inseres, "modifies": total_modifies}

    def bulk_upsert_products(self, produits: List[Dict[str, Any]], batch_size: int = 500) -> int:
        """Insère ou met à jour les métadonnées produits dans 'products' (pour $lookup)."""
        total = 0
        for i in range(0, len(produits), batch_size):
            lot = produits[i : i + batch_size]
            operations = [
                UpdateOne(
                    {"product_id": p["product_id"]},
                    {"$set": p},
                    upsert=True,
                )
                for p in lot
            ]
            if operations:
                res = self.products_collection.bulk_write(operations, ordered=False)
                total += res.upserted_count + res.modified_count
        return total

    def compter(self, filtre: Dict[str, Any] = None) -> int:
        """Compte les documents correspondant au filtre."""
        return self.collection.count_documents(filtre or {})


if __name__ == "__main__":
    from datetime import datetime, timezone
    from app.db.indices import initialiser_collections

    initialiser_collections()
    repo = CommentRepository()

    # 1. Test d'insertion d'un document valide conforme à la Section 5
    doc_test = {
        "comment_id": "test_0001",
        "product_id": "p_test",
        "product_name": "Produit Test",
        "user": "hatime",
        "text": "Excellent test of MongoDB schema validation!",
        "rating": 5,
        "date": datetime.now(timezone.utc),
        "language": "en",
        "source": "amazon",
        "tokens": ["excellent", "test"],
        "sentiment": "positive",
        "sentiment_score": 0.85,
    }
    res = repo.bulk_upsert([doc_test])
    print(f"✅ Test bulk_upsert valide : {res} | Total en base : {repo.compter()}")

    # 2. Test que MongoDB rejette bien un document invalide (date en string)
    try:
        repo.collection.insert_one({"comment_id": "bad_01", "date": "2026-03-14"})
    except WriteError:
        print("✅ Validation serveur MongoDB OK : le document invalide a bien été bloqué !")

    # Nettoyage du document de test pour garder la collection propre avant l'import réel
    repo.collection.delete_one({"comment_id": "test_0001"})
