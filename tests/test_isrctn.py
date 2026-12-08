import pytest
import xmltodict

import tools


def _trial(trial_id: str, title: str, status: str | None) -> dict:
    main = {"trial_id": trial_id, "public_title": title, "hc_freetext": ""}
    if status is not None:
        main["recruitment_status"] = status
    return {"main": main}


def _fake_registry(monkeypatch: pytest.MonkeyPatch, trials: list[dict]) -> None:
    body = xmltodict.unparse({"trials": {"trial": trials}}).encode()

    class Response:
        content = body

    monkeypatch.setattr(tools.requests, "get", lambda *args, **kwargs: Response())


# Issue 1
def test_only_recruiting_trials_are_returned(monkeypatch: pytest.MonkeyPatch) -> None:
    statuses = ["Recruiting", "No longer recruiting", "Not yet recruiting", "Stopped", "??", None]
    _fake_registry(monkeypatch, [_trial(str(i), "Epilepsy study", s) for i, s in enumerate(statuses)])
    assert [t["trial_id"] for t in tools.search_isrctn("epilepsy")] == ["0"]


# Issue 2
@pytest.mark.parametrize("name", ["CAH", "HIV", "MS"])
def test_short_condition_names_match(monkeypatch: pytest.MonkeyPatch, name: str) -> None:
    _fake_registry(monkeypatch, [_trial("1", f"A study of {name} care", "Recruiting")])
    assert len(tools.search_isrctn(name)) == 1


@pytest.mark.parametrize(
    ("query", "text", "expected"),
    [
        ("HIV", "Archive of shivering outcomes", False),
        ("pediatric epilepsy", "Epilepsy in young people", True),
        ("pediatric epilepsy", "Pediatric pain and anxiety", False),
        ("lung cancer", "Breast cancer screening", False),
        ("Prader-Willi Syndrome", "Hunger in Prader-Willi syndrome", True),
        ("Prader-Willi Syndrome", "Polycystic ovary syndrome", False),
        ("", "Anything", False),
    ],
)
def test_relevance_needs_every_identifying_word(query: str, text: str, expected: bool) -> None:
    assert tools._isrctn_is_relevant(query, text) is expected


def test_inclusion_criteria_are_matched_but_exclusion_criteria_are_not(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    by_inclusion = _trial("inclusion", "Cortisol dosing study", "Recruiting")
    by_inclusion["criteria"] = {"inclusion_criteria": "Children with CAH"}
    by_exclusion = _trial("exclusion", "Obesity study", "Recruiting")
    by_exclusion["criteria"] = {"exclusion_criteria": "CAH"}
    _fake_registry(monkeypatch, [by_inclusion, by_exclusion])

    assert [t["trial_id"] for t in tools.search_isrctn("CAH")] == ["inclusion"]
