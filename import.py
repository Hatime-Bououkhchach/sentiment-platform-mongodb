# import.py
import json
import re
from pathlib import Path
from typing import Dict, Any, List
import pandas as pd

from app.schemas.comment import CommentaireContrat
from app.db.indices import initialiser_collections
from app.db.repositories.comment_repo import CommentRepository


DATA_RAW_DIR = Path("data/raw")
SAMPLE_OUT_PATH = Path("data/sample/sample_200.json")


def trouver_fichier_csv() -> Path:
    """Retourne le premier fichier CSV disponible dans data/raw/."""
    fichiers = sorted(DATA_RAW_DIR.glob("*.csv"))
    if not fichiers:
        raise FileNotFoundError("❌ Aucun CSV trouvé dans data/raw/.")
    return fichiers[0]


def nettoyer_str(valeur: Any, defaut: str = "") -> str:
    """Convertit proprement une valeur pandas (potentiellement NaN) en texte."""
    if pd.isna(valeur):
        return defaut
    texte = str(valeur).strip()
    return texte if texte else defaut


def construire_carte_noms_produits(df: pd.DataFrame) -> Dict[str, str]:
    """Associe chaque product_id à un product_name non vide quand il existe."""
    carte: Dict[str, str] = {}
    for _, ligne in df[["id", "name"]].dropna().iterrows():
        pid = nettoyer_str(ligne["id"])
        pname = nettoyer_str(ligne["name"])
        if pid and pname and pid not in carte:
            carte[pid] = pname
    return carte


def extraire_produits(df: pd.DataFrame, carte_noms: Dict[str, str]) -> List[Dict[str, Any]]:
    """Prépare la liste dédupliquée des produits pour la collection 'products'."""
    produits_vus = set()
    produits: List[Dict[str, Any]] = []

    for _, ligne in df.iterrows():
        pid = nettoyer_str(ligne.get("id"))
        if not pid or pid in produits_vus:
            continue
        produits_vus.add(pid)
        produits.append(
            {
                "product_id": pid,
                "product_name": carte_noms.get(pid, f"Produit Amazon {pid}"),
                "brand": nettoyer_str(ligne.get("brand"), "Amazon"),
                "categories": nettoyer_str(ligne.get("categories"), "General"),
                "manufacturer": nettoyer_str(ligne.get("manufacturer"), "Amazon"),
            }
        )
    return produits


def transformer_commentaires(df: pd.DataFrame, carte_noms: Dict[str, str]) -> List[Dict[str, Any]]:
    """Nettoie, convertit les dates et valide chaque ligne avec le Contrat Section 5."""
    # Conversion stricte en vraie date UTC (les dates invalides deviennent NaT)
    df = df.copy()
    df["parsed_date"] = pd.to_datetime(df["reviews.date"], utc=True, errors="coerce")

    # Supprimer les lignes sans texte ou sans date valide
    df = df.dropna(subset=["reviews.text", "parsed_date"])

    documents: List[Dict[str, Any]] = []
    erreurs = 0

    for idx, ligne in df.iterrows():
        texte = nettoyer_str(ligne.get("reviews.text"))
        if not texte:
            continue

        pid = nettoyer_str(ligne.get("id"), "unknown_product")
        pname = nettoyer_str(ligne.get("name")) or carte_noms.get(pid, f"Produit Amazon {pid}")
        utilisateur = nettoyer_str(ligne.get("reviews.username"), "anonymous")

        note_brute = ligne.get("reviews.rating")
        note = None
        if pd.notna(note_brute):
            note_int = int(float(note_brute))
            if 1 <= note_int <= 5:
                note = note_int

        try:
            contrat = CommentaireContrat(
                comment_id=f"c_{int(idx):05d}",
                product_id=pid,
                product_name=pname,
                user=utilisateur,
                text=texte,
                rating=note,
                date=ligne["parsed_date"].to_pydatetime(),
                language="en",
                source="amazon",
                tokens=[],          # Sera rempli par Mohamed (sentiment.py)
                sentiment=None,     # Sera rempli par Mohamed (sentiment.py)
                sentiment_score=None,
            )
            documents.append(contrat.vers_document_mongo())
        except Exception:
            erreurs += 1

    if erreurs:
        print(f"⚠️ {erreurs} lignes ignorées car non conformes au contrat.")
    return documents


def exporter_echantillon_200(documents: List[Dict[str, Any]], chemin_sortie: Path) -> None:
    """
    Génère l'échantillon de 200 documents complets (avec sentiment/tokens dérivés
    de la note pour débloquer l'Équipe A dès le Jour 1) au format Section 5.
    """
    chemin_sortie.parent.mkdir(parents=True, exist_ok=True)

    # Sélectionne jusqu'à 200 avis variés (positifs, neutres, négatifs)
    positifs = [d for d in documents if (d.get("rating") or 0) >= 4][:100]
    neutres = [d for d in documents if d.get("rating") == 3][:50]
    negatifs = [d for d in documents if (d.get("rating") or 5) <= 2][:50]
    selection = (positifs + neutres + negatifs)[:200]

    echantillon = []
    for doc in selection:
        copie = dict(doc)
        note = copie.get("rating") or 3
        if note >= 4:
            copie["sentiment"] = "positive"
            copie["sentiment_score"] = round(0.4 + (note - 3) * 0.25, 2)
        elif note == 3:
            copie["sentiment"] = "neutral"
            copie["sentiment_score"] = 0.0
        else:
            copie["sentiment"] = "negative"
            copie["sentiment_score"] = round(-0.4 - (3 - note) * 0.25, 2)

        # Tokens simples d'exemple pour l'échantillon J1
        mots = re.findall(r"[a-z]{3,}", copie["text"].lower())
        copie["tokens"] = mots[:12]

        # Format MongoDB Extended JSON ($date) comme dans la Section 5 du PDF
        copie["date"] = {"$date": copie["date"].strftime("%Y-%m-%dT%H:%M:%SZ")}
        echantillon.append(copie)

    with open(chemin_sortie, "w", encoding="utf-8") as f:
        json.dump(echantillon, f, ensure_ascii=False, indent=2)

    print(f"✅ Échantillon Équipe A exporté : {chemin_sortie} ({len(echantillon)} documents)")


def main():
    print("=== DÉMARRAGE DU PIPELINE ETL (import.py) ===")
    csv_path = trouver_fichier_csv()
    print(f"1. Lecture de {csv_path}...")
    df = pd.read_csv(csv_path, low_memory=False)

    print("2. Préparation des produits et transformation des commentaires...")
    carte_noms = construire_carte_noms_produits(df)
    produits = extraire_produits(df, carte_noms)
    documents = transformer_commentaires(df, carte_noms)
    print(f"   -> {len(produits)} produits uniques | {len(documents)} commentaires valides prêts.")

    print("3. Export de l'échantillon J1 (200 docs) pour l'Équipe A...")
    exporter_echantillon_200(documents, SAMPLE_OUT_PATH)

    print("4. Initialisation des collections MongoDB et chargement par lots...")
    initialiser_collections()
    repo = CommentRepository()

    nb_prod = repo.bulk_upsert_products(produits, batch_size=500)
    print(f"   -> Collection 'products' mise à jour ({nb_prod} produits).")

    resultat = repo.bulk_upsert(documents, batch_size=1000)
    total_en_base = repo.compter()
    print(f"✅ Import terminé ! Résultat : {resultat} | Total dans sentiment_db.comments : {total_en_base}")


if __name__ == "__main__":
    main()
