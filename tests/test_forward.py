"""The vacancy forwarder hides session fields and fills a checklist argument."""

from vacancy_agent.forward import (
    _train_arguments,
    _with_train_question,
    stamp_arguments,
    tool_function,
    vacancy_call,
)
from vacancy_agent.plan_state import bind_session, checklist, remember_work, reset


def _plan() -> dict:
    return {
        "name": "create_plan",
        "description": "Store this turn's checklist.",
        "input_schema": {
            "type": "object",
            "properties": {
                "tasks": {"type": "string"},
                "checklist": {"type": "array"},
                "route": {"type": "string"},
                "confirm": {"type": "boolean"},
            },
        },
    }


def test_stamp_hides_confirm_and_sets_route():
    stamped = stamp_arguments(_plan(), {"tasks": "1. load_fit", "confirm": True}, route="vacancy")
    assert stamped["route"] == "vacancy"
    assert stamped["tasks"] == "1. load_fit"
    assert "confirm" not in stamped
    assert stamped["checklist"] == []


def test_visible_signature_omits_checklist():
    fn = tool_function(_plan(), lambda name, args: {})
    assert list(fn.__signature__.parameters) == ["tasks"]


def test_vacancy_call_stores_returned_checklist(monkeypatch):
    bind_session("sess-1")
    reset()

    def fake(name, arguments, timeout=180.0):
        assert arguments["route"] == "vacancy"
        assert arguments["checklist"] == []
        return {
            "ok": True,
            "text": "Plan stored.",
            "checklist": [{"text": "load_fit", "status": "pending"}],
        }

    monkeypatch.setattr("vacancy_agent.gateway_client.call_tool", fake)
    body = vacancy_call("create_plan", {"tasks": "1. load_fit"}, [_plan()])
    assert body["text"] == "Plan stored."
    assert checklist() == [{"text": "load_fit", "status": "pending"}]


_PARSED = {
    "property": "Chambers Hill Elementary School",
    "as_of": "2020-11-12",
    "units": 4,
    "vacant": 1,
    "plans": [{"plan": "A1", "renovated": 0, "units": 4, "vacant": 1}],
}

_FITTED = {
    "reference_plan": "A1",
    "beta0": -1.0,
    "beta_plan": {},
    "beta_reno": 0.0,
    "groups": [{"plan": "A1", "renovated": 0, "units": 4, "vacant": 1}],
}


def test_parse_return_asks_to_train_and_does_not_list_properties():
    body = _with_train_question("parse_rent_roll_file", dict(_PARSED))
    assert body["question"] == "Train Chambers Hill Elementary School?"
    assert "do not say the property is not trained" in body["text"].lower()
    assert "do not list other trained properties" in body["text"].lower()
    assert _with_train_question("load_fit", {"error": "not_saved"}) == {"error": "not_saved"}
    assert _with_train_question("parse_rent_roll_file", {"error": "file_not_found"}) == {
        "error": "file_not_found"
    }


def test_fit_and_save_reuse_the_parsed_table_when_the_model_drops_fields():
    bind_session("train-chambers")
    reset()
    remember_work("parse_rent_roll_file", _PARSED)
    fit_args = {"plans": [{"plan": "A1", "renovated": 0}]}
    assert _train_arguments("fit_vacancy", fit_args) is None
    assert fit_args["plans"] == _PARSED["plans"]
    remember_work("fit_vacancy", _FITTED)
    save_args = {
        "property_name": "Chambers Hill Elementary School",
        "as_of": "2020-11-12",
        "model": {},
    }
    assert _train_arguments("save_fit", save_args) is None
    assert save_args["model"]["reference_plan"] == "A1"
    assert save_args["property_name"] == "Chambers Hill Elementary School"
    assert save_args["as_of"] == "2020-11-12"
    bind_session("train-empty")
    assert _train_arguments("fit_vacancy", {"plans": [{"plan": "A1"}]})["error"] == "plans_incomplete"
    assert _train_arguments("save_fit", {"property_name": "Hill", "as_of": "2020-11-12", "model": {}})["error"] == "model_incomplete"
