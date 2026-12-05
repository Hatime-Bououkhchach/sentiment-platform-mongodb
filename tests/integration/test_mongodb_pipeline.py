# tests/integration/test_mongodb_pipeline.py
from datetime import datetime
from app.db.client import get_db, tester_connexion
from app.db.indices import COLLECTION_COMMENTS, COLLECTION_PRODUCTS


def test_connexion_atlas():
    assert tester_connexion() is True


def test_volume_et_contrat_date():
    db = get_db()
    col = db[COLLECTION_COMMENTS]
    assert col.count_documents({}) >= 5000
    exemple = col.find_one({})
    assert isinstance(exemple["date"], datetime)


def test_tous_les_index_presents():
    db = get_db()
    indexes = db[COLLECTION_COMMENTS].index_information()
    attendus = [
        "idx_comment_id_unique",
        "idx_product_id",
        "idx_date",
        "idx_sentiment",
        "idx_text_search",
    ]
    for nom in attendus:
        assert nom in indexes, f"Index manquant : {nom}"


def test_recherche_index_texte():
    db = get_db()
    nb = db[COLLECTION_COMMENTS].count_documents({"$text": {"$search": "battery"}})
    assert nb > 0


def test_pipelines_agregation():
    db = get_db()
    col = db[COLLECTION_COMMENTS]

    # Par produit
    res_prod = list(col.aggregate([
        {"$group": {"_id": "$product_id", "total": {"$sum": 1}, "note": {"$avg": "$rating"}}},
        {"$sort": {"note": -1}},
        {"$limit": 10},
    ]))
    assert len(res_prod) > 0

    # Par mois (prouve que date est bien un vrai type Date)
    res_mois = list(col.aggregate([
        {"$group": {"_id": {"y": {"$year": "$date"}, "m": {"$month": "$date"}}, "n": {"$sum": 1}}},
        {"$limit": 5},
    ]))
    assert len(res_mois) > 0 and res_mois[0]["_id"]["y"] is not None

    # Lookup avec products
    res_lookup = list(col.aggregate([
        {"$lookup": {"from": COLLECTION_PRODUCTS, "localField": "product_id", "foreignField": "product_id", "as": "p"}},
        {"$unwind": "$p"},
        {"$group": {"_id": "$p.brand", "total": {"$sum": 1}}},
    ]))
    assert len(res_lookup) > 0
