# scripts/explore_data.py
import pandas as pd
from pathlib import Path

# Trouve automatiquement le premier fichier CSV dans data/raw/
fichiers_csv = list(Path("data/raw").glob("*.csv"))
if not fichiers_csv:
    raise FileNotFoundError("❌ Aucun fichier CSV trouvé dans data/raw/ !")

DATA_PATH = fichiers_csv[0]
print(f"--- 1. CHARGEMENT DU DATASET : {DATA_PATH} ---")
df = pd.read_csv(DATA_PATH, low_memory=False)

print(f"Nombre total de lignes   : {df.shape[0]}")
print(f"Nombre total de colonnes : {df.shape[1]}")
print(f"Colonnes disponibles     : {df.columns.tolist()}\n")

# Vérification des colonnes nécessaires pour le Contrat Section 5
colonnes_utiles = ["id", "name", "reviews.username", "reviews.text", "reviews.rating", "reviews.date"]
presentes = [c for c in colonnes_utiles if c in df.columns]

print("--- 2. VALEURS MANQUANTES SUR LES COLONNES CLÉS ---")
print(df[presentes].isnull().sum(), "\n")

print("--- 3. RÉPARTITION DES NOTES (rating) ---")
if "reviews.rating" in df.columns:
    print(df["reviews.rating"].value_counts().sort_index(), "\n")

print("--- 4. APERÇU DE 2 LIGNES ---")
print(df[presentes].head(2).to_string())
