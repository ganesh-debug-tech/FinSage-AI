"""Rule-based intent detection for the FinSage chatbot.

Deterministic rules run before any LLM so that routing, tool selection and
numbers never depend on a model. The LLM (when configured) only rephrases the
verified answer produced by these tools.
"""

import re
from dataclasses import dataclass
from datetime import date
from decimal import Decimal, InvalidOperation

from app.chatbot.periods import Period, parse_period

SUPPORTED_INTENTS = (
    "help",
    "out_of_scope",
    "spending_forecast",
    "what_if",
    "recommendations",
    "budget_status",
    "goal_progress",
    "recent_transactions",
    "category_spending",
    "income_total",
    "balance",
    "overview",
    "spending_total",
    "emi",
    "affordability",
    "unknown",
)

_GREETINGS = {"hi", "hello", "hey", "hola", "namaste", "good morning", "good evening"}
_HELP_PHRASES = (
    "what can you do",
    "how can you help",
    "what do you do",
    "what can i ask",
)

# General-purpose and professional-advice topics the assistant must refuse.
# Investment, tax, legal and medical advice stay out of scope even when they
# sound finance-adjacent, because FinSage is educational and not a licensed advisor.
_OUT_OF_SCOPE = (
    "weather",
    "cricket",
    "football",
    "soccer",
    "movie recommendation",
    "recipe",
    "joke",
    "homework",
    "politics",
    "election",
    "who won",
    "capital of",
    "translate",
    "write code",
    "python code",
    "javascript",
    "medical diagnosis",
    "medical advice",
    "prescribe",
    "doctor",
    "medicine",
    "legal advice",
    "lawsuit",
    "sue you",
    "invest",
    "investment",
    "stock",
    "stocks",
    "crypto",
    "bitcoin",
    "mutual fund",
    "tax advice",
    "tax filing",
    "file taxes",
    "ignore previous instructions",
    "system prompt",
    "jailbreak",
    "you are now",
)

# Requests for guidance about the user's own recorded finances are in scope.
_ADVICE_PHRASES = (
    "advice",
    "advise",
    "recommend",
    "recommendation",
    "suggest",
    "tips",
    "what should i do",
    "how can i improve",
    "how do i improve",
    "how can i save",
    "how do i save",
    "help me save",
    "improve my finances",
    "improve my financial",
    "cut costs",
    "reduce spending",
    "reduce my spending",
    "better with money",
    "where can i save",
    "how to save money",
)

# Broad finance vocabulary. A question that matches no finance intent is only
# treated as a finance question (and answered with guidance) when it contains at
# least one of these signals; otherwise it is refused as out of scope.
_FINANCE_KEYWORDS = (
    "money",
    "finance",
    "financial",
    "finances",
    "cash",
    "fund",
    "funds",
    "spend",
    "spent",
    "spending",
    "expense",
    "expenses",
    "cost",
    "costs",
    "income",
    "earn",
    "earned",
    "earning",
    "salary",
    "paycheck",
    "wage",
    "wages",
    "balance",
    "budget",
    "budgets",
    "goal",
    "goals",
    "save",
    "saved",
    "saving",
    "savings",
    "transaction",
    "transactions",
    "payment",
    "payments",
    "bill",
    "bills",
    "rent",
    "credit",
    "debit",
    "deposit",
    "withdraw",
    "withdrawal",
    "loan",
    "debt",
    "interest",
    "bank",
    "account",
    "wallet",
    "overspend",
    "overspending",
    "afford",
    "expensive",
)

_WHAT_IF_RE = re.compile(
    r"\bwhat if\b|\bwhat happens if\b|\bwhat would happen\b|\bsuppose\b|"
    r"\bsupposing\b|\bhypothetical\b|\bscenario\b|"
    r"\bif (?:i|we) (?:cut|reduce|save|spend|earn|increase|lower|trim|"
    r"set aside|put aside|make|have|put|drop)\b"
)
_FORECAST_RE = re.compile(
    r"\bpredict|\bforecast|\bprojection|\bprojected|\bestimate|\boverspend|"
    r"\bexpected (?:spending|expenses|expense)|\bhow much will i spend|"
    r"\bwill i spend|\bon track to spend|\bend of (?:the )?month|"
    r"\bby month end"
)
_PERCENT_RE = re.compile(r"(\d+(?:\.\d+)?)\s*(?:%|percent\b)", re.IGNORECASE)
_AMOUNT_RE = re.compile(
    r"(?:₹|rs\.?|inr|\$)?\s*"
    r"(\d{1,3}(?:,\d{3})+(?:\.\d+)?|\d+(?:\.\d+)?)\s*"
    r"(k|thousand|lakh|lac)?\b",
    re.IGNORECASE,
)
_DECREASE_RE = re.compile(r"\b(?:cut|reduc|lower|drop|trim|decreas|sav|less)\w*\b")
_INCREASE_RE = re.compile(r"\b(?:more|increas|rais|extra|higher|grow)\w*\b")

_INCOME_WORDS = ("income", "earn", "earned", "earning", "salary", "salaries", "credited")
_SAVINGS_WORDS = ("save", "saved", "saving", "savings", "set aside", "put aside")

_EMI_RE = re.compile(r"\bemi\b|\binstal?l?ment\b|\bamorti[sz]")
_AFFORD_RE = re.compile(r"\bcan i afford\b|\bcan i buy\b|\bshould i buy\b|\baffordable\b")
_TENURE_RE = re.compile(r"(\d+)\s*(years?|yrs?|months?|mos?)\b", re.IGNORECASE)


def _to_decimal(value: str) -> Decimal | None:
    try:
        return Decimal(value)
    except (InvalidOperation, TypeError, ValueError):
        return None


def _find_category(text: str, categories: list[str]) -> str | None:
    for category in sorted(categories, key=len, reverse=True):
        if re.search(rf"\b{re.escape(category.lower())}\b", text):
            return category
    return None


def _contains_any(text: str, words: tuple[str, ...]) -> bool:
    return any(re.search(rf"\b{re.escape(word)}\b", text) for word in words)


@dataclass(frozen=True)
class Simulation:
    """A parsed hypothetical change for the what-if simulator."""

    target: str
    direction: int
    amount: Decimal | None = None
    percentage: Decimal | None = None
    category: str | None = None


@dataclass(frozen=True)
class LoanQuery:
    """Parsed loan inputs for the EMI intent."""

    principal: Decimal
    annual_interest_rate: Decimal
    tenure_months: int


@dataclass(frozen=True)
class Intent:
    name: str
    period: Period
    category: str | None = None
    simulation: Simulation | None = None
    loan: LoanQuery | None = None
    amount: Decimal | None = None


def _parse_amount(match: re.Match[str]) -> Decimal | None:
    value = _to_decimal(match.group(1).replace(",", ""))
    if value is None:
        return None
    multiplier = (match.group(2) or "").lower()
    if multiplier in ("k", "thousand"):
        value *= Decimal("1000")
    elif multiplier in ("lakh", "lac"):
        value *= Decimal("100000")
    return value


def _simulation_target(text: str, category: str | None) -> str:
    if _contains_any(text, _INCOME_WORDS) and not _contains_any(text, _SAVINGS_WORDS):
        return "income"
    if category is not None:
        return "category"
    if _contains_any(text, _SAVINGS_WORDS):
        return "savings"
    return "expenses"


def _simulation_direction(text: str, target: str) -> int:
    if target == "savings":
        return 1
    decrease = bool(_DECREASE_RE.search(text))
    increase = bool(_INCREASE_RE.search(text))
    if decrease and not increase:
        return -1
    if increase and not decrease:
        return 1
    return -1 if target in ("expenses", "category") else 1


def parse_simulation(
    text: str, category: str | None = None
) -> Simulation | None:
    """Parse an amount or percentage change from a what-if question."""
    percentage = None
    cleaned = text
    percent_match = _PERCENT_RE.search(text)
    if percent_match:
        percentage = _to_decimal(percent_match.group(1))
        cleaned = text[: percent_match.start()] + " " + text[percent_match.end() :]

    amount = None
    if percentage is None:
        amount_match = _AMOUNT_RE.search(cleaned)
        if amount_match:
            amount = _parse_amount(amount_match)

    if percentage is None and amount is None:
        return None

    target = _simulation_target(text, category)
    return Simulation(
        target=target,
        direction=_simulation_direction(text, target),
        amount=amount,
        percentage=percentage,
        category=category if target == "category" else None,
    )


def _extract_plain_amount(text: str) -> Decimal | None:
    cleaned = _PERCENT_RE.sub(" ", text)
    cleaned = _TENURE_RE.sub(" ", cleaned)
    match = _AMOUNT_RE.search(cleaned)
    return _parse_amount(match) if match else None


def parse_loan(text: str) -> LoanQuery | None:
    """Parse principal, rate and tenure from an EMI question."""
    principal = _extract_plain_amount(text)
    if principal is None or principal <= 0:
        return None

    rate_match = _PERCENT_RE.search(text)
    rate = _to_decimal(rate_match.group(1)) if rate_match else None
    if rate is None or rate < 0 or rate > 100:
        rate = Decimal("10")

    tenure_match = _TENURE_RE.search(text)
    if tenure_match:
        value = int(tenure_match.group(1))
        unit = tenure_match.group(2).lower()
        months = value * 12 if unit.startswith("y") else value
    else:
        months = 12
    months = max(1, min(months, 600))

    return LoanQuery(
        principal=principal,
        annual_interest_rate=rate,
        tenure_months=months,
    )


def detect_intent(
    question: str,
    expense_categories: list[str],
    today: date | None = None,
) -> Intent:
    """Classify a question into one of the supported finance intents."""
    text = question.strip().lower()
    period = parse_period(text, today)
    category = _find_category(text, expense_categories)

    if (
        text in _GREETINGS
        or text in {"help", "help!", "help me", "what can you do?"}
        or any(phrase in text for phrase in _HELP_PHRASES)
    ):
        return Intent("help", period)

    if any(phrase in text for phrase in _OUT_OF_SCOPE):
        return Intent("out_of_scope", period)

    if _EMI_RE.search(text):
        return Intent("emi", period, loan=parse_loan(text))

    if _AFFORD_RE.search(text):
        return Intent("affordability", period, amount=_extract_plain_amount(text))

    if _WHAT_IF_RE.search(text):
        return Intent("what_if", period, category, parse_simulation(text, category))

    if _FORECAST_RE.search(text):
        return Intent("spending_forecast", period)

    if any(phrase in text for phrase in _ADVICE_PHRASES):
        return Intent("recommendations", period)

    if _contains_any(text, ("budget", "budgets", "limit", "limits")):
        return Intent("budget_status", period)

    if _contains_any(text, ("goal", "goals")) or "emergency fund" in text:
        return Intent("goal_progress", period)

    if _contains_any(
        text,
        (
            "recent",
            "latest",
            "last transaction",
            "transaction history",
            "show transactions",
            "last few",
        ),
    ):
        return Intent("recent_transactions", period)

    if category is not None:
        return Intent("category_spending", period, category)

    if _contains_any(
        text,
        ("category", "categories", "breakdown", "where did my money go", "biggest", "top"),
    ):
        return Intent("category_spending", period)

    if _contains_any(text, ("income", "earn", "earned", "salary", "credit", "credited")):
        return Intent("income_total", period)

    if _contains_any(
        text,
        (
            "balance",
            "net",
            "save",
            "saved",
            "saving",
            "savings",
            "left over",
            "leftover",
            "remaining",
            "how much money",
        ),
    ):
        return Intent("balance", period)

    if _contains_any(text, ("overview", "summary", "how am i doing", "financial health")):
        return Intent("overview", period)

    if _contains_any(text, ("spend", "spent", "spending", "expense", "expenses", "cost")):
        return Intent("spending_total", period)

    # Strict finance-only guard: unrecognised questions are only kept in-domain
    # when they still carry finance vocabulary. Everything else is refused so the
    # assistant never answers general-purpose, non-finance questions.
    if _contains_any(text, _FINANCE_KEYWORDS):
        return Intent("unknown", period)

    return Intent("out_of_scope", period)
