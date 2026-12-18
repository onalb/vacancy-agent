"""Remove-all and the trained list read the fit store, not the chat model."""

from __future__ import annotations

import pytest

from vacancy_agent.plan_state import bind_session, clear_pending_delete
from vacancy_agent.store import DirectoryFitStore
from vacancy_agent.tools import configure, list_trained
from vacancy_agent.trained_turns import reply_from_store


def _record(name: str) -> dict:
    return {"property": name, "as_of": "2024-01-01", "groups": []}


@pytest.fixture
def fits(tmp_path, monkeypatch):
    monkeypatch.delenv("CAPABILITIES_GATEWAY_URL", raising=False)
    monkeypatch.delenv("AZURE_STORAGE_ACCOUNT", raising=False)
    monkeypatch.delenv("MCP_URL", raising=False)
    store = DirectoryFitStore(tmp_path)
    configure(store)
    bind_session("trained-turns")
    clear_pending_delete()
    yield store
    clear_pending_delete()


def test_remove_all_clears_the_store_and_the_list_is_empty(fits, tmp_path):
    fits.save(_record("Chambers Hill Elementary School"))
    fits.save(_record("La Cordoba"))
    removed = reply_from_store("remove all properties trained")
    assert removed is not None
    assert "Deleted every trained property." in removed
    assert "2 JSON files were deleted." in removed
    assert list(tmp_path.glob("*.json")) == []
    listed = reply_from_store("What properties are you trained on?")
    assert listed == "No properties are trained yet."
    assert listed == list_trained()["text"]
    assert "Chambers Hill" not in listed
    assert "La Cordoba" not in listed


def test_wrapped_deal_question_uses_the_same_store(fits):
    fits.save(_record("Chambers Hill Elementary School"))
    fits.save(_record("La Cordoba"))
    wrapped = (
        "Do not parse, upload, or train.\n"
        "Question: remove all properties trained? Do not request a rent roll file."
    )
    assert "Deleted every trained property." in (reply_from_store(wrapped) or "")
    follow = (
        "If no building is named, call list_trained_properties.\n"
        "Question: What properties are you trained on?"
    )
    assert reply_from_store(follow) == "No properties are trained yet."


def test_a_score_question_is_not_a_catalog_ask(fits):
    fits.save(_record("La Cordoba"))
    assert reply_from_store("What's the predicted vacancy for La Cordoba?") is None
    assert list_trained()["properties"] == ["La Cordoba"]
