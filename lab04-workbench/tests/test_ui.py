from streamlit.testing.v1 import AppTest


def start(service) -> AppTest:
    at = AppTest.from_file("../streamlit_app.py", default_timeout=60)
    at.session_state["service"] = service
    return at.run()


def test_three_tabs_and_no_errors(service):
    at = start(service)
    assert not at.exception
    assert [t.label for t in at.tabs] == [
        "Питання до бази знань",
        "Команда агентів",
        "Історія і метрики",
    ]


def test_chat_answer_with_sources(service):
    at = start(service)
    at.chat_input[0].set_value("Який код стану для створення?").run()
    assistant = [m for m in at.chat_message if m.name == "assistant"]
    text = assistant[-1].markdown[0].value
    assert "[REST API#Коди станів](obsidian://open?vault=kb-vault" in text
    assert "Фрагменти, знайдені агентом" in text


def test_team_run_and_human_approval(service):
    at = start(service)
    at.text_area[0].input("Сервіс бронювання переговорних кімнат.")
    at.button[0].click().run()
    assert any("openapi" in c.value for c in at.code)
    save = next(b for b in at.button if b.label == "Зберегти в Obsidian (Inbox)")
    assert save.disabled
    at.text_input[0].input("Євсєєва")
    at.checkbox[0].check().run()
    next(b for b in at.button if b.label == "Зберегти в Obsidian (Inbox)").click().run()
    assert any("Збережено" in s.value for s in at.success)
    assert list((service.vault / "Inbox").glob("*.md"))


def test_missing_configuration_is_reported(monkeypatch):
    import streamlit as st

    st.cache_resource.clear()
    monkeypatch.setenv("OBSIDIAN_VAULT", "/nonexistent/path/to/vault")
    at = AppTest.from_file("../streamlit_app.py", default_timeout=60).run()
    assert not at.exception
    assert "Не вдалося запустити сервіс" in at.error[0].value