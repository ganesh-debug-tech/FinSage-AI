"""Natural-language date-period parsing for chatbot questions."""

import re
from dataclasses import dataclass
from datetime import date, timedelta

_MONTHS = {
    "january": 1, "jan": 1,
    "february": 2, "feb": 2,
    "march": 3, "mar": 3,
    "april": 4, "apr": 4,
    "may": 5,
    "june": 6, "jun": 6,
    "july": 7, "jul": 7,
    "august": 8, "aug": 8,
    "september": 9, "sep": 9, "sept": 9,
    "october": 10, "oct": 10,
    "november": 11, "nov": 11,
    "december": 12, "dec": 12,
}


@dataclass(frozen=True)
class Period:
    """Inclusive start / exclusive end date range used by finance tools."""

    start: date | None
    end: date | None
    label: str
    month: int | None = None
    year: int | None = None


def _month_bounds(year: int, month: int) -> tuple[date, date]:
    start = date(year, month, 1)
    end = date(year + 1, 1, 1) if month == 12 else date(year, month + 1, 1)
    return start, end


def _shift_month(year: int, month: int, delta: int) -> tuple[int, int]:
    index = year * 12 + (month - 1) + delta
    return index // 12, index % 12 + 1


def _month_period(year: int, month: int, label: str) -> Period:
    start, end = _month_bounds(year, month)
    return Period(start=start, end=end, label=label, month=month, year=year)


def parse_period(question: str, today: date | None = None) -> Period:
    """Extract one supported period from the question (default: this month)."""
    text = question.lower()
    reference = today or date.today()

    if "last month" in text or "previous month" in text:
        year, month = _shift_month(reference.year, reference.month, -1)
        return _month_period(year, month, "Last month")

    if "this year" in text or "current year" in text:
        return Period(
            start=date(reference.year, 1, 1),
            end=date(reference.year + 1, 1, 1),
            label="This year",
            year=reference.year,
        )

    if "last year" in text or "previous year" in text:
        return Period(
            start=date(reference.year - 1, 1, 1),
            end=date(reference.year, 1, 1),
            label="Last year",
            year=reference.year - 1,
        )

    days_match = re.search(r"\b(?:last|past)\s+(\d{1,3})\s+days?\b", text)
    if days_match:
        days = max(1, min(int(days_match.group(1)), 365))
        return Period(
            start=reference - timedelta(days=days - 1),
            end=reference + timedelta(days=1),
            label=f"In the last {days} days",
        )

    if any(phrase in text for phrase in ("all time", "overall", "ever since")):
        return Period(start=None, end=None, label="Overall")

    for name, month in _MONTHS.items():
        if re.search(rf"\b{name}\b", text):
            return _month_period(
                reference.year,
                month,
                f"In {name.capitalize()} {reference.year}",
            )

    return _month_period(reference.year, reference.month, "This month")
