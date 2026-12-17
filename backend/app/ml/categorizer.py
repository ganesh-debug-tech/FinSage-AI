"""Naive Bayes category suggestion trained on a user's own transactions.

The keyword categoriser remains the deterministic default. This lightweight
model provides *suggestions* learned from the descriptions the user has already
categorised, so it improves as more history is recorded.
"""

import math
import re
from collections import Counter, defaultdict

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import Transaction, TransactionType
from app.services.categorization import categorize_description

_TOKEN_RE = re.compile(r"[a-z]{2,}")


def _tokenize(text: str | None) -> list[str]:
    return _TOKEN_RE.findall((text or "").lower())


class NaiveBayesModel:
    def __init__(self) -> None:
        self.class_counts: Counter[str] = Counter()
        self.token_counts: defaultdict[str, Counter[str]] = defaultdict(Counter)
        self.vocabulary: set[str] = set()

    @property
    def sample_count(self) -> int:
        return sum(self.class_counts.values())

    def train(self, samples: list[tuple[str, str | None]]) -> None:
        for category, description in samples:
            tokens = _tokenize(description)
            if not tokens:
                continue
            self.class_counts[category] += 1
            for token in tokens:
                self.token_counts[category][token] += 1
                self.vocabulary.add(token)

    def predict(self, description: str | None) -> tuple[str | None, float]:
        tokens = _tokenize(description)
        if not tokens or not self.class_counts:
            return None, 0.0

        vocabulary_size = max(len(self.vocabulary), 1)
        scores: dict[str, float] = {}
        for category, count in self.class_counts.items():
            score = math.log(count / self.sample_count)
            token_total = sum(self.token_counts[category].values())
            for token in tokens:
                occurrences = self.token_counts[category][token]
                score += math.log(
                    (occurrences + 1) / (token_total + vocabulary_size)
                )
            scores[category] = score

        best_category = max(scores, key=scores.get)
        peak = max(scores.values())
        normaliser = sum(math.exp(score - peak) for score in scores.values())
        confidence = math.exp(scores[best_category] - peak) / normaliser
        return best_category, confidence


def suggest_category(
    db: Session,
    user_id: int,
    transaction_type: TransactionType,
    description: str | None,
    min_confidence: float = 0.6,
) -> tuple[str, float, str]:
    """Return ``(category, confidence, method)`` for a description.

    Keyword rules win when they match. Otherwise the Naive Bayes model trained
    on the user's labelled history is consulted; if it is not confident enough,
    the keyword fallback (usually ``Other``) is returned.
    """
    keyword_category = categorize_description(transaction_type, description)
    if keyword_category != "Other":
        return keyword_category, 1.0, "keyword"

    rows = db.execute(
        select(Transaction.category, Transaction.description).where(
            Transaction.user_id == user_id,
            Transaction.transaction_type == transaction_type,
            Transaction.description.is_not(None),
        )
    ).all()
    model = NaiveBayesModel()
    model.train([(row[0], row[1]) for row in rows])

    predicted, confidence = model.predict(description)
    if (
        predicted is not None
        and model.sample_count >= 3
        and confidence >= min_confidence
    ):
        return predicted, round(confidence, 3), "model"
    return keyword_category, 1.0, "fallback"
