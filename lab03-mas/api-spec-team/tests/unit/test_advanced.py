import asyncio

from app.agent import build_workflow
from app.kb_tool import search_knowledge
from app.nodes import has_critical_security_risk
from run_cli import run_once
from tests.fixtures import APPROVE, ERROR_REVIEW, GOOD_SPEC, REQUEST, SEC_REVIEW
from tests.scripted import ScriptedLlm


def test_search_knowledge_runs_safely():
    res = search_knowledge("HTTP status codes")
    assert isinstance(res, str) and len(res) > 0


def test_has_critical_security_risk_detects_bola():
    assert has_critical_security_risk({"sec_review": SEC_REVIEW}) is True
    assert has_critical_security_risk(
        {"sec_review": {"issues": [{"category": "Rate Limiting"}]}}
    ) is False


def test_human_gate_auto_approved_flow():
    model = ScriptedLlm(
        model="scripted",
        script={
            "REST API architect": [GOOD_SPEC],
            "API error-handling specialist": [ERROR_REVIEW],
            "API security engineer": [SEC_REVIEW],
            "lead API reviewer": [APPROVE],
        },
    )
    result = asyncio.run(
        run_once(build_workflow(model, use_human_gate=True), REQUEST)
    )
    assert result["state"]["human_approved"] is True
    assert result["state"]["stop_reason"] == "approved"