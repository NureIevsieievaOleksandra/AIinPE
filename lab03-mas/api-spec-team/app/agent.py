"""Мультиагентна система «Специфікація REST API» на графі ADK 2.x."""

import os

from google.adk import Workflow
from google.adk.apps import App
from google.adk.models import Gemini
from google.adk.models.base_llm import BaseLlm
from google.adk.workflow import JoinNode
from google.genai import types

from .agents import build_agents
from .nodes import format_check, gate, human_gate, intake, publish, reject

MODEL = os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite")


def build_workflow(
    model: BaseLlm | str,
    use_kb: bool = False,
    use_human_gate: bool = False,
) -> Workflow:
    a = build_agents(model)
    reviews = JoinNode(name="reviews")

    after_intake = a["kb_researcher"] if use_kb else a["resource_designer"]
    edges = [
        ("START", intake),
        (intake, {"ok": after_intake, "reject": reject}),
    ]
    if use_kb:
        edges.append((a["kb_researcher"], a["resource_designer"]))

    edges += [
        (a["resource_designer"], format_check),
        (
            format_check,
            {
                "ok": (a["error_designer"], a["security_reviewer"]),
                "fix": a["resource_designer"],
            },
        ),
        (a["error_designer"], reviews),
        (a["security_reviewer"], reviews),
        (reviews, a["api_reviewer"], gate),
    ]

    if use_human_gate:
        edges += [
            (gate, {"revise": a["resource_designer"], "publish": human_gate}),
            (human_gate, {"approved": publish, "rejected": reject}),
        ]
    else:
        edges.append((gate, {"revise": a["resource_designer"], "publish": publish}))

    return Workflow(
        name="api_spec_team",
        max_concurrency=2,
        edges=edges,
    )


root_agent = build_workflow(
    Gemini(model=MODEL, retry_options=types.HttpRetryOptions(attempts=3)),
    use_kb=True,
    use_human_gate=False,
)

app = App(root_agent=root_agent, name="app")