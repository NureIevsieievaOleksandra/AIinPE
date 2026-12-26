import pytest


def test_team_uses_knowledge_base_context(service):
    events = []
    run = service.run_team("Сервіс бронювання переговорних кімнат.", on_event=events.append)
    assert run.openapi_yaml.startswith("openapi:")
    assert run.result.state["kb_context"].startswith(("<fragment", "NOT_FOUND"))
    assert any(e["node"].startswith("retrieve_context") for e in events)
    assert service.history.get(run.run_id)["stop_reason"] == "approved"


def test_ask_returns_verified_sources(service):
    answer = service.ask("Який код стану для створення ресурсу?")
    labels = [s["label"] for s in answer.sources]
    assert "[[REST API#Коди станів]]" in answer.text
    assert answer.invalid_citations == []
    assert any(label.startswith("REST API#") for label in labels)
    assert answer.sources[0]["url"].startswith("obsidian://open?vault=kb-vault&file=")


def test_save_spec_requires_reviewer(service):
    run = service.run_team("Сервіс бронювання переговорних кімнат.")
    with pytest.raises(ValueError):
        service.save_spec(run, reviewer="   ")
    path = service.save_spec(run, reviewer="Євсєєва")
    assert path.parent.name == "Inbox"
    assert 'approved_by: "Євсєєва"' in path.read_text(encoding="utf-8")