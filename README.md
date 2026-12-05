# Plateforme d'Analyse des Sentiments (MongoDB)

Mini-projet NoSQL d'analyse des sentiments sur des avis produits Amazon (`sentiment_db`), avec base MongoDB Atlas, pipelines d'agrégation, moteur NLP et tableau de bord Streamlit.

## Équipes & Branches Git
- **main** : socle commun validé (schéma, config, livrables intégrés)
- **hatime** (Équipe B) : base MongoDB, validation `$jsonSchema`, `import.py`, index + `explain()`, `aggregations.js`, `mongodump`
- **mohamed** (Équipe B) : nettoyage texte, tokens, `sentiment.py`, évaluation
- **iqbal** (Équipe A) : structure Streamlit, connexion MongoDB (`db.py`), filtres, vue d'ensemble, explorateur
- **chaimae** (Équipe A) : graphiques Plotly, évolution temporelle, page produits, mots fréquents, design

## Installation rapide (pour l'équipe)

    python -m venv .venv
    .\.venv\Scripts\Activate.ps1
    pip install -r requirements.txt
    Copy-Item .env.example .env

*(Demander le lien MONGO_URI en privé à Hatime — ne jamais commiter `.env` !)*

## Livrables MongoDB déjà en place (Hatime)
- **Contrat de données (Section 5)** : `app/schemas/comment.py` (`CommentaireContrat` + `$jsonSchema`)
- **Import ETL & échantillon J1** : `import.py` -> `data/sample/sample_200.json`
- **Index & Benchmark `explain()`** : `app/db/indices.py` & `scripts/benchmark_indexes.py` (`COLLSCAN` 27 ms -> `IXSCAN` 4 ms)
- **6+ Agrégations** : `aggregations.js` (`par_sentiment`, `par_produit`, `par_mois`, `par_source_langue`, `mots_frequents`, `par_marque_lookup`)
- **Tests** : `python -m pytest -v`
