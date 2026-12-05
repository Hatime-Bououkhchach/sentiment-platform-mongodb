# tests/unit/test_schema_contract.py
from datetime import datetime, timezone
import pytest
from pydantic import ValidationError
from app.schemas.comment import CommentaireContrat


def test_document_valide_section_5():
    """Vérifie qu'un document conforme à la Section 5 est accepté."""
    doc = CommentaireContrat(
        comment_id="c_0001",
        product_id="p_12",
        product_name="Casque Bluetooth X200",
        user="user_458",
        text="Great sound quality, battery is okay.",
        rating=4,
        date=datetime(2026, 3, 14, tzinfo=timezone.utc),
        language="en",
        source="amazon",
        tokens=["great", "sound", "quality"],
        sentiment="positive",
        sentiment_score=0.42,
    )
    mongo_doc = doc.vers_document_mongo()
    assert mongo_doc["sentiment"] == "positive"
    assert isinstance(mongo_doc["date"], datetime)


def test_sentiment_francais_rejete():
    """Vérifie que 'positif' (non conforme au contrat) est rejeté."""
    with pytest.raises(ValidationError):
        CommentaireContrat(
            comment_id="c_0002",
            product_id="p_12",
            product_name="Casque",
            user="user_1",
            text="Bien",
            date=datetime.now(timezone.utc),
            language="en",
            source="amazon",
            sentiment="positif",
        )


def test_score_hors_bornes_rejete():
    """Vérifie qu'un score > 1 ou < -1 est rejeté."""
    with pytest.raises(ValidationError):
        CommentaireContrat(
            comment_id="c_0003",
            product_id="p_12",
            product_name="Casque",
            user="user_1",
            text="Bien",
            date=datetime.now(timezone.utc),
            language="en",
            source="amazon",
            sentiment="positive",
            sentiment_score=1.5,
        )
