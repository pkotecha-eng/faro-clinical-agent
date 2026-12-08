import json
from pathlib import Path

RESULTS = Path(__file__).resolve().parents[1] / "eval" / "results.json"


def test_tc_002_casgevy_thalassemia_approval_date() -> None:
    results = json.loads(RESULTS.read_text())["results"]
    report = next(r["report"] for r in results if r["id"] == "tc_002")
    assert "In January 2024, the FDA approved Casgevy" in report
    assert "In 2023, the FDA approved Casgevy" not in report
