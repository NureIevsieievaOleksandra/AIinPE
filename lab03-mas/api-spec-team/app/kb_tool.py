import os
from pathlib import Path

KB_VAULT_PATH = Path(os.getenv("KB_VAULT_PATH", Path.home() / "kb-vault"))


def search_knowledge(query: str, limit: int = 3) -> str:
    if not KB_VAULT_PATH.exists():
        return f"[kb-vault не знайдено за шляхом {KB_VAULT_PATH}] Рекомендовано перевірити HTTP-методи, коди 4xx/5xx, версіонування та OpenAPI."

    terms = [t.lower() for t in query.split() if len(t) > 2]
    matches: list[tuple[int, str, str]] = []

    for md_file in KB_VAULT_PATH.rglob("*.md"):
        try:
            text = md_file.read_text(encoding="utf-8", errors="ignore")
        except OSError:
            continue
        low = text.lower()
        score = sum(low.count(t) for t in terms) if terms else 0
        if score > 0:
            snippet = text[:350].replace("\n", " ").strip()
            matches.append((score, md_file.name, snippet))

    matches.sort(key=lambda x: x[0], reverse=True)
    if not matches:
        return f"За запитом '{query}' у {KB_VAULT_PATH} збігів не знайдено."

    return "\n".join(f"- [{name}]: {snippet}..." for _, name, snippet in matches[:limit])