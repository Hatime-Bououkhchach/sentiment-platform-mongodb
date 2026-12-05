// aggregations.js — Pipelines d'agrégation officiels (Hatime — Équipe B)
// Exécution : mongosh "<MONGO_URI>" --file aggregations.js

const database = db.getSiblingDB("sentiment_db");
const comments = database.getCollection("comments");

// 1. Nombre de commentaires par sentiment (+ note et score moyens)
const par_sentiment = [
  {
    $group: {
      _id: "$sentiment",
      total_commentaires: { $sum: 1 },
      score_moyen: { $avg: "$sentiment_score" },
      note_moyenne: { $avg: "$rating" }
    }
  },
  { $sort: { total_commentaires: -1 } }
];

// 2. Score moyen et note moyenne par produit (tous produits + Top 10 / Flop 10)
const par_produit = [
  {
    $group: {
      _id: "$product_id",
      product_name: { $first: "$product_name" },
      total_avis: { $sum: 1 },
      score_moyen: { $avg: "$sentiment_score" },
      note_moyenne: { $avg: "$rating" }
    }
  },
  { $match: { total_avis: { $gte: 5 } } },
  { $sort: { note_moyenne: -1, score_moyen: -1 } }
];

const top_10_produits = [...par_produit, { $limit: 10 }];

const flop_10_produits = [
  {
    $group: {
      _id: "$product_id",
      product_name: { $first: "$product_name" },
      total_avis: { $sum: 1 },
      score_moyen: { $avg: "$sentiment_score" },
      note_moyenne: { $avg: "$rating" }
    }
  },
  { $match: { total_avis: { $gte: 5 } } },
  { $sort: { note_moyenne: 1, score_moyen: 1 } },
  { $limit: 10 }
];

// 3. Évolution du sentiment par mois ($year et $month sur la vraie date MongoDB)
const par_mois = [
  {
    $group: {
      _id: {
        year: { $year: "$date" },
        month: { $month: "$date" },
        sentiment: "$sentiment"
      },
      total_commentaires: { $sum: 1 },
      score_moyen: { $avg: "$sentiment_score" },
      note_moyenne: { $avg: "$rating" }
    }
  },
  { $sort: { "_id.year": 1, "_id.month": 1 } }
];

// 4. Répartition par langue et par source
const par_source_langue = [
  {
    $group: {
      _id: { source: "$source", language: "$language" },
      total_commentaires: { $sum: 1 },
      score_moyen: { $avg: "$sentiment_score" },
      note_moyenne: { $avg: "$rating" }
    }
  },
  { $sort: { total_commentaires: -1 } }
];

// 5. Mots les plus fréquents ($unwind sur tokens -> $group -> $sort)
const mots_frequents = [
  { $unwind: "$tokens" },
  {
    $group: {
      _id: { mot: "$tokens", sentiment: "$sentiment" },
      frequence: { $sum: 1 }
    }
  },
  { $sort: { frequence: -1 } },
  { $limit: 20 }
];

// 6. Jointure $lookup avec la collection 'products' (analyse par marque / brand)
const par_marque_lookup = [
  {
    $lookup: {
      from: "products",
      localField: "product_id",
      foreignField: "product_id",
      as: "produit_info"
    }
  },
  { $unwind: "$produit_info" },
  {
    $group: {
      _id: "$produit_info.brand",
      total_commentaires: { $sum: 1 },
      note_moyenne: { $avg: "$rating" },
      score_moyen: { $avg: "$sentiment_score" }
    }
  },
  { $sort: { total_commentaires: -1 } }
];

// --- Exécution de vérification dans mongosh ---
print("=== 1. PAR SENTIMENT ===");
printjson(comments.aggregate(par_sentiment).toArray());

print("\n=== 2A. TOP 10 PRODUITS ===");
printjson(comments.aggregate(top_10_produits).toArray().slice(0, 3));

print("\n=== 2B. FLOP 10 PRODUITS ===");
printjson(comments.aggregate(flop_10_produits).toArray().slice(0, 3));

print("\n=== 3. PAR MOIS (5 premiers) ===");
printjson(comments.aggregate(par_mois).toArray().slice(0, 5));

print("\n=== 4. PAR SOURCE & LANGUE ===");
printjson(comments.aggregate(par_source_langue).toArray());

print("\n=== 5. MOTS FREQUENTS (5 premiers) ===");
printjson(comments.aggregate(mots_frequents).toArray().slice(0, 5));

print("\n=== 6. LOOKUP SUR PRODUCTS (PAR MARQUE) ===");
printjson(comments.aggregate(par_marque_lookup).toArray());
