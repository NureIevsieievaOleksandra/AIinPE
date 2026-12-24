import asyncio

from app.agent import build_workflow
from app.nodes import MAX_DRAFTS
from run_cli import run_once
from tests.fixtures import APPROVE, ERROR_REVIEW, GOOD_SPEC, REQUEST, SEC_REVIEW
from tests.scripted import ScriptedLlm


def run(script):
    model = ScriptedLlm(model="scripted", script=script)
    return asyncio.run(run_once(build_workflow(model), REQUEST)), model


def test_approved_on_first_round():
    result, model = run(
        {
            "REST API architect": [GOOD_SPEC],
            "API error-handling specialist": [ERROR_REVIEW],
            "API security engineer": [SEC_REVIEW],
            "lead API reviewer": [APPROVE],
        }
    )
    state = result["state"]
    assert state["stop_reason"] == "approved" and state["drafts"] == 1
    assert "## Безпека API" in state["report"]
    assert sorted(model.calls) == [
        "API error-handling specialist",
        "API security engineer",
        "REST API architect",
        "lead API reviewer",
    ]


def test_revise_loop_then_approve():
    result, model = run(
        {
            "REST API architect": [GOOD_SPEC, GOOD_SPEC],
            "API error-handling specialist": [ERROR_REVIEW],
            "API security engineer": [SEC_REVIEW],
            "lead API reviewer": [
                {"decision": "REVISE", "comments": ["додай пагінацію для GET /rooms"]},
                APPROVE,
            ],
        }
    )
    assert result["state"]["drafts"] == 2
    assert model.calls.count("REST API architect") == 2


def test_loop_is_bounded():
    result, model = run(
        {
            "REST API architect": [GOOD_SPEC],
            "API error-handling specialist": [ERROR_REVIEW],
            "API security engineer": [SEC_REVIEW],
            "lead API reviewer": [{"decision": "REVISE", "comments": ["ще"]}],
        }
    )
    assert result["state"]["stop_reason"] == "max_drafts"
    assert model.calls.count("lead API reviewer") == MAX_DRAFTS


def test_bad_format_goes_back_without_reviewers():
    bad = {
        **GOOD_SPEC,
        "endpoints": [
            {
                "method": "FETCH",
                "path": "api/v1/rooms",
                "summary": "Невалідний метод і немає 4xx",
                "request_body": "none",
                "responses": ["200 OK"],
            }
        ],
    }
    result, model = run(
        {
            "REST API architect": [bad, GOOD_SPEC],
            "API error-handling specialist": [ERROR_REVIEW],
            "API security engineer": [SEC_REVIEW],
            "lead API reviewer": [APPROVE],
        }
    )
    assert model.calls[:2] == ["REST API architect", "REST API architect"]
    assert result["state"]["stop_reason"] == "approved"


def test_short_request_is_rejected_without_llm():
    model = ScriptedLlm(model="scripted", script={})
    result = asyncio.run(run_once(build_workflow(model), "API"))
    assert model.calls == []
    assert any("Запит відхилено" in r["text"] for r in result["trace"])