# scripts/benchmark_indexes.py
from pathlib import Path
from typing import Dict, Any
from app.db.client import get_db
from app.db.indices import COLLECTION_COMMENTS, creer_index_recherche, lister_index


def extraire_stage_principal(plan: Dict[str, Any]) -> str:
    """Parcourt récursivement le plan MongoDB (compatible MongoDB 6/7/8) pour trouver COLLSCAN ou IXSCAN."""
    if not isinstance(plan, dict):
        return "UNKNOWN"
    stage = plan.get("stage", "")
    if "IXSCAN" in stage or "COLLSCAN" in stage:
        return stage
    for cle in ("queryPlan", "inputStage"):
        if cle in plan:
            trouve = extraire_stage_principal(plan[cle])
            if trouve != "UNKNOWN":
                return trouve
    for enfant in plan.get("inputStages", []):
        trouve = extraire_stage_principal(enfant)
        if trouve != "UNKNOWN":
            return trouve
    return stage or "UNKNOWN"


def mesurer_requete(col, filtre: Dict[str, Any]) -> Dict[str, Any]:
    """Exécute find(filtre).explain() et extrait les métriques de performance."""
    explication = col.find(filtre).explain()
    stats = explication.get("executionStats", {})
    winning_plan = explication.get("queryPlanner", {}).get("winningPlan", {})

    return {
        "stage": extraire_stage_principal(winning_plan),
        "nReturned": stats.get("nReturned", 0),
        "totalKeysExamined": stats.get("totalKeysExamined", 0),
        "totalDocsExamined": stats.get("totalDocsExamined", 0),
        "executionTimeMillis": stats.get("executionTimeMillis", 0),
    }


def main():
    db = get_db()
    col = db[COLLECTION_COMMENTS]

    # Prend un product_id réel existant dans la collection
    exemple = col.find_one({}, {"product_id": 1})
    if not exemple:
        raise RuntimeError("❌ Collection comments vide ! Lance d'abord 'python import.py'.")

    pid = exemple["product_id"]
    filtre = {"product_id": pid}
    print(f"=== BENCHMARK EXPLAIN() SUR product_id='{pid}' ===\n")

    # 1. Mesure AVANT index
    avant = mesurer_requete(col, filtre)
    print(f"1) SANS INDEX : {avant}")

    # 2. Création des 4 index B3 (product_id, date, sentiment, text)
    print("\n2) Création des index B3...")
    creer_index_recherche()
    index_actifs = lister_index()
    print(f"   Index actifs : {index_actifs}\n")

    # 3. Mesure APRÈS index
    apres = mesurer_requete(col, filtre)
    print(f"3) AVEC INDEX : {apres}")

    # 4. Test rapide de l'index texte ($text)
    nb_battery = col.count_documents({"$text": {"$search": "battery"}})
    print(f"\n4) Test index texte ('$search': 'battery') : {nb_battery} commentaires trouvés.")

    # 5. Sauvegarde du comparatif pour ton rapport
    rapport_path = Path("docs/captures/benchmark_explain.txt")
    rapport_path.parent.mkdir(parents=True, exist_ok=True)
    contenu = (
        f"Benchmark MongoDB explain() sur filtre {filtre}\n"
        f"{'-' * 55}\n"
        f"AVANT INDEX : stage={avant['stage']} | docsExaminés={avant['totalDocsExamined']} | "
        f"clesExaminées={avant['totalKeysExamined']} | renvoyés={avant['nReturned']} | temps={avant['executionTimeMillis']} ms\n"
        f"APRES INDEX : stage={apres['stage']} | docsExaminés={apres['totalDocsExamined']} | "
        f"clesExaminées={apres['totalKeysExamined']} | renvoyés={apres['nReturned']} | temps={apres['executionTimeMillis']} ms\n"
        f"Index actifs : {index_actifs}\n"
        f"Recherche texte ('battery') : {nb_battery} résultats\n"
    )
    rapport_path.write_text(contenu, encoding="utf-8")
    print(f"\n✅ Résultat sauvegardé dans {rapport_path}")


if __name__ == "__main__":
    main()
