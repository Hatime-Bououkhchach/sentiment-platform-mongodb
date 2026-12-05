# app/schemas/comment.py
from datetime import datetime, timezone
from typing import List, Literal, Optional, Dict, Any
from pydantic import BaseModel, Field, field_validator

SentimentLiteral = Literal["positive", "neutral", "negative"]


class CommentaireContrat(BaseModel):
    """
    Contrat officiel (Section 5) pour un document dans sentiment_db.comments.
    """
    comment_id: str = Field(..., min_length=1, description="Identifiant unique du commentaire")
    product_id: str = Field(..., min_length=1, description="Identifiant du produit")
    product_name: str = Field(..., min_length=1, description="Nom lisible du produit")
    user: str = Field(..., min_length=1, description="Identifiant ou pseudo de l'utilisateur")
    text: str = Field(..., min_length=1, description="Texte brut du commentaire")
    rating: Optional[int] = Field(default=None, ge=1, le=5, description="Note de 1 à 5")
    date: datetime = Field(..., description="Vraie date MongoDB (BSON Date)")
    language: str = Field(..., min_length=2, max_length=5, description="Code langue: en, fr, ar")
    source: str = Field(..., min_length=1, description="Source: amazon, imdb, etc.")

    # Champs remplis par Mohamed (sentiment.py), ou pré-remplis dans l'échantillon J1
    tokens: List[str] = Field(default_factory=list, description="Liste de mots nettoyés")
    sentiment: Optional[SentimentLiteral] = Field(default=None, description="positive, neutral ou negative")
    sentiment_score: Optional[float] = Field(default=None, ge=-1.0, le=1.0, description="Score entre -1 et 1")

    @field_validator("date")
    @classmethod
    def normaliser_date_utc(cls, valeur: datetime) -> datetime:
        """Assure que la date a un fuseau UTC propre pour MongoDB."""
        if valeur.tzinfo is None:
            return valeur.replace(tzinfo=timezone.utc)
        return valeur.astimezone(timezone.utc)

    def vers_document_mongo(self) -> Dict[str, Any]:
        """Convertit le modèle en dictionnaire Python prêt pour PyMongo."""
        return self.model_dump()


# Règle de validation côté serveur MongoDB ($jsonSchema)
MONGODB_JSON_SCHEMA: Dict[str, Any] = {
    "$jsonSchema": {
        "bsonType": "object",
        "required": [
            "comment_id",
            "product_id",
            "product_name",
            "user",
            "text",
            "date",
            "language",
            "source",
        ],
        "properties": {
            "comment_id": {"bsonType": "string"},
            "product_id": {"bsonType": "string"},
            "product_name": {"bsonType": "string"},
            "user": {"bsonType": "string"},
            "text": {"bsonType": "string"},
            "rating": {"bsonType": ["int", "null"], "minimum": 1, "maximum": 5},
            "date": {"bsonType": "date"},
            "language": {"bsonType": "string"},
            "source": {"bsonType": "string"},
            "tokens": {"bsonType": "array", "items": {"bsonType": "string"}},
            "sentiment": {
                "oneOf": [
                    {"enum": ["positive", "neutral", "negative"]},
                    {"bsonType": "null"},
                ]
            },
            "sentiment_score": {
                "oneOf": [
                    {"bsonType": ["double", "int"], "minimum": -1, "maximum": 1},
                    {"bsonType": "null"},
                ]
            },
        },
    }
}
