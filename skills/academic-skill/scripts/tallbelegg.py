"""Flag changes to recorded quantities. No inference about their meaning or significance."""

import re
from collections import Counter
from decimal import Decimal

# Expand number words only inside an explicit "n of N" construction. An
# isolated "en" or "one" in prose need not denote a measured quantity.
COUNT_WORDS = {
    word: str(i) for words in (
        "null en to tre fire fem seks sju åtte ni ti elleve tolv tretten fjorten femten seksten sytten atten nitten tjue",
        "null ein to tre fire fem seks sju åtte ni ti elleve tolv tretten fjorten femten seksten sytten atten nitten tjue",
        "zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen "
        "seventeen eighteen nineteen twenty",
    ) for i, word in enumerate(words.split())
}
COUNT_WORDS.update({"ett": "1", "én": "1", "ei": "1", "eitt": "1", "syv": "7"})
COUNT = r"(?:[0-9]+|" + "|".join(COUNT_WORDS) + ")"
COUNT_PHRASE = re.compile(
    rf"(?<!\w)(?<!\d[.,])({COUNT})\s+"
    r"(?:av\s+(?:(?:de|dei)\s+(?:(?:samme|same|opprinnelige|opphavlege)\s+)?)?"
    r"|(?:out\s+)?of\s+(?:the\s+(?:(?:original|same)\s+)?)?)"
    rf"({COUNT})(?!\w|[.,]\d)", re.I,
)


def count_phrase(match):
    return "/".join(COUNT_WORDS.get(word.lower(), word) for word in match.groups())


VALUE = r"[+−-]?(?:[0-9]+(?:[.,][0-9]+)?|[.,][0-9]+)"
UNITS = (
    r"(?i:prosentpoeng|percentage\s+points?|percent(?:age)?|prosent|points?|poeng|pp)|%"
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
    for match in QUANTITY.finditer(COUNT_PHRASE.sub(count_phrase, text)):
        number = Decimal(match["value"].replace("−", "-").replace(",", "."))
        total = Decimal(match["denominator"]) if match["denominator"] else None
        unit = " ".join((match["unit"] or "").split())
        unit = ALIASES.get(unit, ALIASES.get(unit.lower(), unit.lower()))
        operator = match["operator"]
        yield number, total, unit, {"<=": "≤", ">=": "≥"}.get(operator, operator)


# The same "1,200" may denote 1.2 or 1200. Compound units, references to
# tables like A1, and scientific notation can also leave unmatched digits.
POSSIBLE_GROUPING = re.compile(r"(?<!\d)[1-9][0-9]{0,2}[.,\u00a0\u202f ][0-9]{3}(?!\d)")


def needs_manual_check(text):
    if POSSIBLE_GROUPING.search(text) or re.search(r"[−+-]\s+\d", text):
        return True
    remainder = QUANTITY.sub("", COUNT_PHRASE.sub(count_phrase, text))
    return any(char.isnumeric() for char in remainder)


def compare(claim, quotes):
    """Report one-based positions of unmatched quantities without echoing the text."""
    quotes = tuple(quotes)
    available = Counter(number for quote in quotes for number in quantities(quote))
    requested = list(quantities(claim))
    unmatched = []
    for position, number in enumerate(requested, 1):
        if available[number]:
            available[number] -= 1
        else:
            unmatched.append(position)
    result = {"checked": len(requested), "unmatched": unmatched}
    if not unmatched and len(quotes) == 1 and len(requested) > 1:
        original = list(quantities(quotes[0]))
        if len(original) == len(requested) and original != requested:
            result["check_order"] = True
    if any(needs_manual_check(text) for text in (claim, *quotes)):
        result["check_format"] = True
    return result
