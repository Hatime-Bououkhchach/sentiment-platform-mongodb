# Modèle de Données, Indexation et Agrégations MongoDB — Hatime (Équipe B)

## 1. Architecture & Modèle de Données (`sentiment_db`)
La base de données NoSQL repose sur MongoDB Atlas (`sentiment_db`) et contient deux collections :
- **`comments`** (34 537 avis Amazon en anglais, importés via `import.py` en `bulk_write` idempotent).
- **`products`** (42 produits uniques avec `brand`, `categories`, `manufacturer` pour les jointures `$lookup`).

### Contrat du document (`comments`) & Validation `$jsonSchema`
Chaque document respecte le format d'équipe : `comment_id`, `product_id`, `product_name`, `user`, `text`, `rating` (1–5), `date` (**vrai type BSON Date** pour les agrégations temporelles), `language` (`"en"`), `source` (`"amazon"`), `tokens` (`array`), `sentiment` (`positive` | `neutral` | `negative` | `null` avant traitement NLP), `sentiment_score` (`[-1, 1]`).
Une règle **`$jsonSchema`** côté serveur garantit qu'aucun script ne peut insérer une date en texte ou un sentiment hors contrat.

## 2. Stratégie d'Indexation & Mesure `explain()`
Cinq index métier ont été créés sur `comments` :
1. **`idx_comment_id_unique`** (`unique: true`) : garantit l'absence de doublons lors de ré-imports.
2. **`idx_product_id`** (`{ product_id: 1 }`) : accélère le filtrage par produit (page Produits).
3. **`idx_date`** (`{ date: -1 }`) : accélère le tri chronologique et les filtres par période.
4. **`idx_sentiment`** (`{ sentiment: 1 }`) : accélère le filtrage par polarité.
5. **`idx_text_search`** (`{ text: "text" }`) : permet la recherche par mot-clé (`$text`, ex: `1 251` avis pour `"battery"`).

### Comparaison mesurée (`find({ product_id: "AVqkIhwDv8e3D1O-lebb" }).explain("executionStats")`)
| Scénario | Étape (`stage`) | Documents examinés | Clés examinées | Documents renvoyés | Temps |
| :--- | :--- | :---: | :---: | :---: | :---: |
| **Sans index** | `COLLSCAN` | 34 537 | 0 | 2 814 | 27 ms |
| **Avec index** | `IXSCAN` | **2 814** | 2 814 | 2 814 | **4 ms** |

**Gain constaté :** suppression totale des lectures inutiles (**12,3× moins de documents parcourus**) et temps réduit de **27 ms à 4 ms**.

## 3. Pipelines d'Agrégation (`aggregations.js`)
Six pipelines réutilisables ont été livrés à l'Équipe A :
- `par_sentiment`, `par_produit` (`top_10_produits` / `flop_10_produits`), `par_mois` (`$year`/`$month`), `par_source_langue`, `mots_frequents` (`$unwind` sur `tokens`), et `par_marque_lookup` (`$lookup` sur `products`).
