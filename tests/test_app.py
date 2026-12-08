import sys
import types
from pathlib import Path
from unittest.mock import MagicMock

import pytest
from streamlit.testing.v1 import AppTest

APP = str(Path(__file__).resolve().parents[1] / "app.py")


@pytest.fixture
def fakes(monkeypatch: pytest.MonkeyPatch) -> types.SimpleNamespace:
    """Replace the pipeline and database so no network or API calls happen."""
    crew = types.ModuleType("crew")
    crew.run_faro = MagicMock(return_value="# Report\nFIRST REPORT")
    db = types.ModuleType("db")
    for name in ("log_session", "update_session_report_generated",
                 "update_session_downloaded", "update_session_feedback"):
        setattr(db, name, MagicMock())
    monkeypatch.setitem(sys.modules, "crew", crew)
    monkeypatch.setitem(sys.modules, "db", db)
    return types.SimpleNamespace(run=crew.run_faro, log=db.log_session)


def _submit(app: AppTest, condition: str = "epilepsy", consent: bool = True) -> None:
    app.text_input[0].set_value(condition)
    app.checkbox(key="consent").set_value(consent)
    app.button[0].click().run()


def _page_text(app: AppTest) -> str:
    return " ".join(e.value for e in [*app.markdown, *app.success])


# Issue 4
@pytest.mark.parametrize("second", ["pipeline_error", "no_condition", "no_consent"])
def test_failed_request_removes_previous_report(fakes: types.SimpleNamespace, second: str) -> None:
    app = AppTest.from_file(APP).run()
    _submit(app)
    assert "FIRST REPORT" in _page_text(app)

    if second == "pipeline_error":
        fakes.run.side_effect = RuntimeError("boom")
        _submit(app)
    elif second == "no_condition":
        _submit(app, condition="")
    else:
        _submit(app, consent=False)

    assert app.error
    assert "FIRST REPORT" not in _page_text(app)
    assert "Your report is ready" not in _page_text(app)


# Issue 6
def test_nothing_is_saved_without_consent(fakes: types.SimpleNamespace) -> None:
    app = AppTest.from_file(APP).run()
    assert any("saves what you enter" in c.value for c in app.caption)
    assert app.checkbox(key="consent").value is False

    _submit(app, consent=False)

    fakes.log.assert_not_called()
    fakes.run.assert_not_called()


def test_consent_allows_saving(fakes: types.SimpleNamespace) -> None:
    app = AppTest.from_file(APP).run()
    _submit(app)
    fakes.log.assert_called_once()
    fakes.run.assert_called_once()
