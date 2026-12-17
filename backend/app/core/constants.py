"""Application-wide constants (non-secret)."""

#: Default currency used across the UI, reports and chatbot responses.
DEFAULT_CURRENCY = "INR"
DEFAULT_CURRENCY_SYMBOL = "₹"

#: Canonical expense categories. Users can add custom categories, but these
#: are seeded for every new account and are the targets of the keyword
#: categoriser implemented in Phase 4.
DEFAULT_EXPENSE_CATEGORIES: tuple[str, ...] = (
    "Food",
    "Transportation",
    "Shopping",
    "Entertainment",
    "Education",
    "Healthcare",
    "Housing",
    "Utilities",
    "Travel",
    "Other",
)

#: Suggested income categories.
DEFAULT_INCOME_CATEGORIES: tuple[str, ...] = (
    "Salary",
    "Freelance",
    "Business",
    "Investment",
    "Gift",
    "Other",
)
