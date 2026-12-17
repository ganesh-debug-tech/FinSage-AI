"""Keyword-based transaction categorisation.

A deterministic, explainable classifier used before any ML model is introduced.
Rules are matched with word boundaries and longest-keyword-first so that phrases
like "mobile bill" win over "mobile".
"""

import re

from app.models.enums import TransactionType

_EXPENSE_KEYWORDS: dict[str, tuple[str, ...]] = {
    "Food": (
        "food", "restaurant", "cafe", "coffee", "tea", "lunch", "dinner",
        "breakfast", "snack", "snacks", "meal", "grocery", "groceries",
        "supermart", "bakery", "canteen", "mess", "pizza", "burger", "dominos",
        "kfc", "mcdonald", "swiggy", "zomato", "milk", "vegetables", "fruits",
    ),
    "Transportation": (
        "uber", "ola", "rapido", "cab", "taxi", "auto", "bus", "metro",
        "train", "railway", "fuel", "petrol", "diesel", "parking", "toll",
        "commute", "transport",
    ),
    "Shopping": (
        "amazon", "flipkart", "myntra", "ajio", "clothes", "clothing", "shoes",
        "footwear", "dress", "fashion", "shopping", "mall", "electronics",
        "mobile phone", "laptop", "headphone", "watch", "accessories",
    ),
    "Entertainment": (
        "netflix", "prime video", "hotstar", "spotify", "youtube premium",
        "movie", "cinema", "pvr", "inox", "game", "gaming", "concert", "party",
        "subscription", "amusement",
    ),
    "Education": (
        "tuition", "course", "udemy", "coursera", "college", "school",
        "university", "exam fee", "semester fee", "books", "textbook",
        "stationery", "notebook", "education", "workshop", "certification",
    ),
    "Healthcare": (
        "hospital", "doctor", "medicine", "medicines", "pharmacy", "medical",
        "clinic", "dentist", "dental", "lab test", "diagnostic",
        "health insurance", "apollo", "practo",
    ),
    "Housing": (
        "rent", "house rent", "maintenance", "apartment", "flat", "hostel",
        "society maintenance", "property tax", "home loan",
    ),
    "Utilities": (
        "electricity", "electricity bill", "water bill", "gas bill",
        "cooking gas", "broadband", "wifi", "internet", "recharge", "dth",
        "cable", "mobile bill", "phone bill", "utility", "utilities",
    ),
    "Travel": (
        "flight", "airfare", "airline", "indigo", "spicejet", "hotel", "resort",
        "airbnb", "trip", "vacation", "tour", "visa", "irctc", "makemytrip",
        "goibibo", "yatra", "holiday",
    ),
}

_INCOME_KEYWORDS: dict[str, tuple[str, ...]] = {
    "Salary": ("salary", "payroll", "wages", "monthly salary", "bonus"),
    "Freelance": ("freelance", "consulting", "client payment", "upwork", "fiverr"),
    "Business": ("business", "sales", "revenue", "shop income", "invoice"),
    "Investment": (
        "dividend", "interest", "investment", "stock", "mutual fund", "sip",
        "returns", "capital gain",
    ),
    "Gift": ("gift", "cashback"),
}


def _build_rules(mapping: dict[str, tuple[str, ...]]) -> tuple[tuple[str, str], ...]:
    rules = [(keyword, category) for category, words in mapping.items() for keyword in words]
    return tuple(sorted(rules, key=lambda item: len(item[0]), reverse=True))


_EXPENSE_RULES = _build_rules(_EXPENSE_KEYWORDS)
_INCOME_RULES = _build_rules(_INCOME_KEYWORDS)


def categorize_description(
    transaction_type: TransactionType, description: str | None
) -> str:
    """Return the best matching category for a transaction description."""
    text = (description or "").strip().lower()
    if not text:
        return "Other"

    rules = _EXPENSE_RULES if transaction_type == TransactionType.EXPENSE else _INCOME_RULES
    for keyword, category in rules:
        if re.search(rf"\b{re.escape(keyword)}\b", text):
            return category
    return "Other"
