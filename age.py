"""Pure parsing of the free-text age field."""

import re

_AGE_PART = re.compile(
    r"(\d+(?:\.\d+)?)[\s-]*(years?|yrs?|y/?o|y|months?|mos?|m|weeks?|wks?|w|days?|d)(?![a-z])"
)
_BARE_NUMBER = re.compile(r"\d+(?:\.\d+)?")
_YEARS_PER_UNIT = {"y": 1.0, "m": 1 / 12, "w": 7 / 365.25, "d": 1 / 365.25}


def parse_age_years(age: str) -> float | None:
    """Return the age in years, or None if the text is not understood.

    A number with no unit is read as years. Mixed units are summed
    ("8 years 6 months" is 8.5).
    """
    text = age.strip().lower()
    if _BARE_NUMBER.fullmatch(text):
        return float(text)
    parts = _AGE_PART.findall(text)
    if not parts:
        return None
    return sum(float(number) * _YEARS_PER_UNIT[unit[0]] for number, unit in parts)


def is_pediatric(age: str) -> bool:
    years = parse_age_years(age)
    return years is not None and years < 18
