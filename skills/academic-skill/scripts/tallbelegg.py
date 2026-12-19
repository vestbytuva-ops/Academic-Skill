"""Flag changes to recorded quantities. No inference about their meaning or significance."""

import re
from collections import Counter
from decimal import Decimal

VALUE = r"[+−-]?(?:[0-9]+(?:[.,][0-9]+)?|[.,][0-9]+)"
QUANTITY = re.compile(
    rf"(?<!\w)(?<!\d[.,])(?P<value>{VALUE})"
    r"(?:\s*(?:/|av\b|of\b|out\s+of\b)\s*(?P<denominator>[0-9]+))?"
    r"(?!\w|[.,]\d)", re.IGNORECASE,
)


def quantities(text):
    """Keep numerators and denominators together, with exact decimal comparison."""
    for match in QUANTITY.finditer(text):
        number = Decimal(match["value"].replace("−", "-").replace(",", "."))
        total = Decimal(match["denominator"]) if match["denominator"] else None
        yield number, total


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
