import asyncio
import csv
import json
from pathlib import Path

from app.nodes import format_issues
from run_cli import run_once

HERE = Path(__file__).parent


def metrics(state: dict, result: dict) -> dict:
    spec = state.get("api_spec") or {}
    err = state.get("error_review") or {}
    sec = state.get("sec_review") or {}
    endpoints = spec.get("endpoints", [])
    return {
        "endpoints": len(endpoints),
        "format_issues": len(format_issues(spec)) if spec else None,
        "completeness": err.get("completeness"),
        "error_cases": len(err.get("error_cases", [])),
        "sec_issues": len(sec.get("issues", [])),
        "sec_categories": len({i["category"] for i in sec.get("issues", [])}),
        "drafts": state.get("drafts", 1),
        "stop_reason": state.get("stop_reason", "single call"),
        "llm_calls": sum(result["llm_calls"].values()),
        "tokens": sum(result["tokens"].values()),
        "seconds": result["seconds"],
    }


async def experiment(team, solo, requests: list[dict], pause: float = 30.0) -> list[dict]:
    rows = []
    for item in requests:
        for system, agent in (("team", team), ("solo", solo)):
            result = await run_once(agent, item["request"])
            state = result["state"]
            if system == "solo":
                state = state.get("solo") or {}
            rows.append({"id": item["id"], "system": system, **metrics(state, result)})
            await asyncio.sleep(pause)
    return rows


def main() -> None:
    from google.adk.models import Gemini
    from google.genai import types

    from app.agent import MODEL, build_workflow
    from app.baseline import build_solo_agent

    model = Gemini(model=MODEL, retry_options=types.HttpRetryOptions(attempts=3))
    requests = json.loads((HERE / "requests.json").read_text(encoding="utf-8"))
    rows = asyncio.run(experiment(build_workflow(model), build_solo_agent(model), requests))
    with open(HERE / "results.csv", "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=rows[0].keys())
        writer.writeheader()
        writer.writerows(rows)
    for row in rows:
        print(row)


if __name__ == "__main__":
    main()