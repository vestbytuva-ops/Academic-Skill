"""Flag changes to recorded quantities. No inference about their meaning or significance."""

import re
from collections import Counter
from decimal import Decimal

VALUE = r"[+−-]?(?:[0-9]+(?:[.,][0-9]+)?|[.,][0-9]+)"
UNITS = (
    r"(?i:prosentpoeng|percentage\s+points?|percent(?:age)?|prosent|points?|poeng)|%"
    r"|µg|μg|mg|kg|g|mm|cm|km|m|mL|ml|L|ms|s|min|h|°C|°F"
)
ALIASES = {
    "percent": "%", "percentage": "%", "prosent": "%", "prosentpoeng": "pp",
    "percentage point": "pp", "percentage points": "pp", "points": "point",
    "poeng": "point", "μg": "µg", "mL": "ml",
}
QUANTITY = re.compile(
    rf"(?<!\d[.,])(?:(?P<operator><=|>=|[<>≤≥])\s*|(?<!\w))(?P<value>{VALUE})"
    r"(?:\s*(?:/|(?i:av\b|of\b|out\s+of\b))\s*(?P<denominator>[0-9]+)"
    rf"|\s*(?P<unit>{UNITS}))?(?!\w|[.,]\d)"
)


def quantities(text):
    """Keep numerators and denominators together, with exact decimal comparison."""
    for match in QUANTITY.finditer(text):
        number = Decimal(match["value"].replace("−", "-").replace(",", "."))
        total = Decimal(match["denominator"]) if match["denominator"] else None
        unit = " ".join((match["unit"] or "").split())
        unit = ALIASES.get(unit, ALIASES.get(unit.lower(), unit.lower()))
        operator = match["operator"]
        yield number, total, unit, {"<=": "≤", ">=": "≥"}.get(operator, operator)


def compare(claim, quotes):
    """Report one-based positions of unmatched quantities without echoing the text."""
    available = Counter(number for quote in quotes for number in quantities(quote))
    requested = list(quantities(claim))
    unmatched = []
    for position, number in enumerate(requested, 1):
        if available[number]:
            available[number] -= 1
        else:
            unmatched.append(position)
    return {"checked": len(requested), "unmatched": unmatched}
