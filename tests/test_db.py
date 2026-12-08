import importlib
import logging
import sys
import types
from unittest.mock import MagicMock

import pytest


@pytest.fixture
def db(monkeypatch: pytest.MonkeyPatch) -> types.ModuleType:
    """Import the real db.py against a fake Supabase client."""
    fake = types.ModuleType("supabase")
    fake.create_client = MagicMock()
    fake.Client = object
    monkeypatch.setitem(sys.modules, "supabase", fake)
    monkeypatch.delitem(sys.modules, "db", raising=False)
    module = importlib.import_module("db")
    for name in ("SUPABASE_URL", "SUPABASE_KEY", "SUPABASE_SERVICE_KEY"):
        monkeypatch.setenv(name, "test")
    yield module
    sys.modules.pop("db", None)


def test_insert_does_not_ask_for_the_row_back(db: types.ModuleType) -> None:
    table = db.create_client.return_value.table.return_value
    assert db.log_session("sid", "condition", "profile") is True
    assert table.insert.call_args.kwargs == {"returning": "minimal"}


@pytest.mark.parametrize(
    ("function", "args"),
    [
        ("update_session_report_generated", ("sid",)),
        ("update_session_downloaded", ("sid",)),
        ("update_session_feedback", ("sid", "positive")),
    ],
)
def test_updates_do_not_ask_for_rows_back(db: types.ModuleType, function: str, args: tuple) -> None:
    table = db.create_client.return_value.table.return_value
    getattr(db, function)(*args)
    assert table.update.call_args.kwargs == {"returning": "minimal"}


def test_failure_is_logged_as_error_without_row_contents(
    db: types.ModuleType, caplog: pytest.LogCaptureFixture
) -> None:
    class Rejected(Exception):
        code = "42501"
        message = "row-level security"
        details = "Failing row contains (PRIVATE MEDICAL TEXT)"

        def __str__(self) -> str:
            return self.details

    db.create_client.return_value.table.return_value.insert.side_effect = Rejected()
    with caplog.at_level(logging.ERROR):
        assert db.log_session("sid", "condition", "PRIVATE MEDICAL TEXT") is False

    assert [r.levelno for r in caplog.records] == [logging.ERROR]
    assert "SUPABASE session insert FAILED" in caplog.text
    assert "42501" in caplog.text
    assert "PRIVATE MEDICAL TEXT" not in caplog.text
