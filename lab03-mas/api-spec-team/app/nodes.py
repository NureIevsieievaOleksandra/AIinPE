import re

from google.adk import Context, Event

MAX_DRAFTS = 3
MAX_REQUEST_CHARS = 2000
ALLOWED_HTTP_METHODS = {"GET", "POST", "PUT", "PATCH", "DELETE", "HEAD", "OPTIONS"}
HTTP_4XX = re.compile(r"\b4\d{2}\b")


def as_text(node_input) -> str:
    if hasattr(node_input, "parts"):
        return "".join(p.text or "" for p in node_input.parts or [])
    return str(node_input or "")


def intake(ctx: Context, node_input) -> Event:
    text = as_text(node_input).strip()
    ctx.state["drafts"] = 0
    ctx.state["feedback"] = ""
    ctx.state["format_issues"] = []
    ctx.state["auto_approve_human"] = True
    if len(text) < 15:
        return Event(route="reject", output="Опишіть API або систему щонайменше одним реченням.")
    if len(text) > MAX_REQUEST_CHARS:
        return Event(
            route="reject",
            output=f"Запит довший за {MAX_REQUEST_CHARS} символів; скоротіть його.",
        )
    ctx.state["request"] = text
    return Event(route="ok", output=text)


def format_issues(spec: dict) -> list[str]:
    issues = []
    endpoints = spec.get("endpoints") or []
    if not 3 <= len(endpoints) <= 8:
        issues.append(f"Потрібно 3-8 ендпоінтів, отримано {len(endpoints)}.")
    for i, ep in enumerate(endpoints, 1):
        method = str(ep.get("method", "")).strip().upper()
        path = str(ep.get("path", "")).strip()
        responses = ep.get("responses") or []
        if method not in ALLOWED_HTTP_METHODS:
            issues.append(
                f"Ендпоінт {i} ({path or '?'}) має невалідний HTTP-метод '{method}'."
            )
        if not path.startswith("/"):
            issues.append(f"Ендпоінт {i} ({method}): шлях '{path}' має починатися з '/'.")
        if not any(HTTP_4XX.search(str(r)) for r in responses):
            issues.append(
                f"Ендпоінт {i} ({method} {path}) не має жодної відповіді 4xx."
            )
    return issues


def format_check(ctx: Context, node_input) -> Event:
    ctx.state["drafts"] = ctx.state.get("drafts", 0) + 1
    issues = format_issues(node_input or {})
    if issues and ctx.state["drafts"] < MAX_DRAFTS:
        ctx.state["feedback"] = "Виправ формат специфікації: " + " ".join(issues)
        return Event(route="fix", output=issues)
    ctx.state["format_issues"] = issues
    return Event(route="ok", output=node_input)


def gate(ctx: Context, node_input) -> Event:
    verdict = node_input or {}
    if verdict.get("decision") == "APPROVE":
        ctx.state["stop_reason"] = "approved"
        return Event(route="publish", output=verdict)
    if ctx.state.get("drafts", 0) >= MAX_DRAFTS:
        ctx.state["stop_reason"] = "max_drafts"
        return Event(route="publish", output=verdict)
    ctx.state["feedback"] = "; ".join(verdict.get("comments", []))
    return Event(route="revise", output=verdict)


def render_report(state: dict) -> str:
    """Збирає підсумковий Markdown-звіт зі стану сесії."""
    spec = state.get("api_spec") or {}
    err = state.get("error_review") or {}
    sec = state.get("sec_review") or {}
    verdict = state.get("verdict") or {}

    lines = [
        f"# {spec.get('title', 'REST API Specification')}",
        "",
        f"**Base path:** `{spec.get('base_path', '/api/v1')}`",
        "",
        "## Ендпоінти",
    ]
    for ep in spec.get("endpoints", []):
        responses = ", ".join(str(r) for r in ep.get("responses", []))
        lines.append(
            f"- **{ep.get('method', '?')} `{ep.get('path', '?')}`** — {ep.get('summary', '')} "
            f"(Body: `{ep.get('request_body', 'none')}`; Responses: {responses})"
        )

    lines += [
        "",
        "## Припущення",
        *[f"- {a}" for a in spec.get("assumptions", [])],
        "",
        f"## Обробка помилок (повнота {err.get('completeness', '?')}/5)",
        *[
            f"- **{ec['status_code']} `{ec['error_code']}`** ({ec['endpoint']}): {ec['message']}"
            for ec in err.get("error_cases", [])
        ],
    ]
    if err.get("missing_cases"):
        lines += ["", "Відсутні крайові випадки:", *[f"- {m}" for m in err["missing_cases"]]]

    lines += [
        "",
        "## Безпека API",
        *[
            f"- **{s['category']}** (`{s['endpoint']}`): {s['description']} → {s['mitigation']}"
            for s in sec.get("issues", [])
        ],
        "",
        "## Рішення",
        f"{verdict.get('decision', '?')} після {state.get('drafts', 0)} чернеток "
        f"(причина зупинки: {state.get('stop_reason', '?')}).",
    ]
    if verdict.get("decision") != "APPROVE" and verdict.get("comments"):
        lines += ["", "Невиконані зауваження:", *[f"- {c}" for c in verdict["comments"]]]
    if state.get("format_issues"):
        lines += ["", "Порушення формату:", *[f"- {i}" for i in state["format_issues"]]]
    return "\n".join(lines)


def publish(ctx: Context, node_input) -> Event:
    report = render_report(ctx.state.to_dict())
    ctx.state["report"] = report
    return Event(message=report, output=report)


def reject(ctx: Context, node_input) -> Event:
    return Event(message=f"Запит відхилено: {node_input}", output=None)

def has_critical_security_risk(state: dict) -> bool:
    sec = state.get("sec_review") or {}
    return any(
        issue.get("category") in {"AuthN/AuthZ", "BOLA/IDOR"}
        for issue in sec.get("issues", [])
    )


def human_gate(ctx: Context, node_input) -> Event:
    if not has_critical_security_risk(ctx.state.to_dict()):
        ctx.state["human_approved"] = True
        return Event(route="approved", output=node_input)

    if ctx.state.get("auto_approve_human"):
        ctx.state["human_approved"] = True
        return Event(route="approved", output=node_input)

    answer = input(
        "\n[HUMAN-IN-THE-LOOP] Знайдено критичні ризики (AuthN/AuthZ або BOLA/IDOR). "
        "Опублікувати специфікацію? (y/n): "
    ).strip().lower()
    if answer in {"y", "yes", "т", "так"}:
        ctx.state["human_approved"] = True
        return Event(route="approved", output=node_input)

    ctx.state["human_approved"] = False
    ctx.state["stop_reason"] = "human_rejected"
    return Event(route="rejected", output="Публікацію відхилено людиною через ризики безпеки.")