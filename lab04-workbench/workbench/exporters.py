import re
from datetime import date
from pathlib import Path

import yaml

def to_openapi_yaml(spec: dict) -> str:
    if not spec:
        return ""

    if "openapi" in spec and "paths" in spec:
        doc = spec
    else:
        title = spec.get("title") or spec.get("name") or "REST API"
        version = spec.get("version") or "1.0.0"
        description = spec.get("description") or ""
        paths: dict = {}

        for ep in spec.get("endpoints", []):
            path = ep.get("path", "/")
            method = str(ep.get("method", "get")).lower()
            responses = ep.get("responses") or {"200": {"description": "Успішна відповідь"}}
            if isinstance(responses, list):
                responses = {
                    str(r.get("status", "200")): {"description": r.get("description", "OK")}
                    for r in responses
                    if isinstance(r, dict)
                }
            operation = {
                "summary": ep.get("summary") or ep.get("description") or "",
                "responses": responses,
            }
            if ep.get("auth") or ep.get("security"):
                operation["security"] = [{"bearerAuth": []}]
            paths.setdefault(path, {})[method] = operation

        doc = {
            "openapi": "3.0.3",
            "info": {
                "title": title,
                "version": version,
                "description": description,
            },
            "paths": paths or {"/health": {"get": {"summary": "Health check", "responses": {"200": {"description": "OK"}}}}},
        }

    return yaml.safe_dump(doc, allow_unicode=True, sort_keys=False)


def slugify(title: str) -> str:
    """Безпечне ім'я файла: літери (зокрема кирилиця), цифри, пробіли, дефіси."""
    cleaned = re.sub(r"[^\w\s-]", "", title, flags=re.UNICODE).strip()
    return re.sub(r"\s+", " ", cleaned)[:80] or "api-spec"


def to_vault_note(spec: dict, report: str, run_id: str, reviewer: str, openapi_yaml: str = "") -> str:
    tags = "[api-spec, openapi, generated, approved]"
    yaml_block = f"\n## OpenAPI YAML\n\n```yaml\n{openapi_yaml.strip()}\n```\n" if openapi_yaml else ""
    return (
        f"---\n"
        f"tags: {tags}\n"
        f"source: \"workbench run {run_id}\"\n"
        f"approved_by: \"{reviewer}\"\n"
        f"updated: {date.today().isoformat()}\n"
        f"---\n"
        f"{report}\n"
        f"{yaml_block}"
    )


def save_to_vault(vault: Path, note_text: str, title: str, folder: str = "Inbox") -> Path:
    """Пише нотатку лише в папку Inbox сховища і ніколи не перезаписує наявну."""
    target_dir = (vault / folder).resolve()
    if not target_dir.is_relative_to(vault.resolve()):
        raise ValueError("folder outside the vault")
    target_dir.mkdir(parents=True, exist_ok=True)
    base = slugify(title)
    path, n = target_dir / f"{base}.md", 2
    while path.exists():
        path, n = target_dir / f"{base} ({n}).md", n + 1
    path.write_text(note_text, encoding="utf-8")
    return path