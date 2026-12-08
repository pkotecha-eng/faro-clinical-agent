import pytest

from age import is_pediatric


# Issue 3
@pytest.mark.parametrize(
    "age",
    ["8", "8 years old", "8-year-old", "8yo", "8 y/o", "18 months", "30 months", "18mo",
     "8 years 6 months", "17 years 11 months", "10 months old", "6 weeks", "10 days", "2.5 years"],
)
def test_children_are_pediatric(age: str) -> None:
    assert is_pediatric(age)


@pytest.mark.parametrize(
    "age", ["18", "18 years", "28 years old", "45yo", "216 months", "", "unknown", "eight"]
)
def test_adults_and_unreadable_ages_are_not_labelled(age: str) -> None:
    assert not is_pediatric(age)
