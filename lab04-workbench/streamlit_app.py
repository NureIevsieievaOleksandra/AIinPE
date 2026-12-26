import pandas as pd
import streamlit as st

from workbench.service import WorkbenchService, build_service

MAX_TEAM_RUNS = 10  # захист квоти: запусків команди за сесію
NODE_LABELS = {
    "intake": "Перевірка запиту",
    "retrieve_context": "Пошук стандартів у базі знань",
    "resource_designer": "Архітектор проєктує REST API",
    "format_check": "Перевірка формату",
    "error_designer": "Спеціаліст з обробки помилок",
    "security_reviewer": "Інженер безпеки",
    "reviews": "Збирання рецензій",
    "api_reviewer": "Головний рецензент API",
    "gate": "Рішення",
    "publish": "Формування звіту",
    "reject": "Запит відхилено",
}

st.set_page_config(
    page_title="Робоче місце розробника API", page_icon="🛠️", layout="wide"
)


@st.cache_resource
def cached_service() -> WorkbenchService:
    return build_service()


def get_service() -> WorkbenchService | None:
    if "service" in st.session_state:
        return st.session_state["service"]
    try:
        return cached_service()
    except Exception as exc:
        st.error(f"Не вдалося запустити сервіс: {exc}")
        st.info(
            "Перевірте .env (GEMINI_API_KEY, OBSIDIAN_VAULT, CHROMA_PATH) "
            "і виконайте індексацію: uv run python -m kb.indexer"
        )
        return None


service = get_service()
if service is None:
    st.stop()

state = st.session_state
state.setdefault("messages", [])
state.setdefault("team_runs", 0)

tab_ask, tab_team, tab_history = st.tabs(
    ["Питання до бази знань", "Команда агентів", "Історія і метрики"]
)

with tab_ask:
    for message in state.messages:
        with st.chat_message(message["role"]):
            st.markdown(message["content"])
    question = st.chat_input("Запитайте про стандарти REST API (методи, статуси, версіонування...)")
    if question:
        state.messages.append({"role": "user", "content": question})
        with st.status("Агент шукає в базі знань…", expanded=False) as status:

            def log(event: dict) -> None:
                if event["author"] != "user" and event["text"]:
                    status.write(f"{event['author']}: {event['text'][:80]}")

            answer = service.ask(question, on_event=log)
            status.update(label="Відповідь готова", state="complete")
        sources = "\n".join(f"- [{s['label']}]({s['url']})" for s in answer.sources)
        content = answer.linked_text + (
            f"\n\n**Фрагменти, знайдені агентом:**\n{sources}" if sources else ""
        )
        if answer.invalid_citations:
            content += (
                "\n\n:warning: Посилання без підтвердження: "
                + ", ".join(answer.invalid_citations)
            )
        state.messages.append({"role": "assistant", "content": content})
        st.rerun()

with tab_team:
    with st.form("team_form"):
        request = st.text_area(
            "Опис REST API або нової функції",
            height=120,
            placeholder="Сервіс бронювання переговорних кімнат: перегляд вільних слотів, створення та скасування бронювання.",
        )
        submitted = st.form_submit_button(
            "Запустити команду",
            disabled=state.team_runs >= MAX_TEAM_RUNS,
        )
    if submitted and request.strip():
        state.team_runs += 1
        with st.status("Команда працює…", expanded=True) as status:

            def show(event: dict) -> None:
                base = event["node"].split("@")[0]
                if base in NODE_LABELS:
                    route = f" → {event['route']}" if event["route"] else ""
                    status.write(f"{NODE_LABELS[base]}{route}")

            state.last_run = service.run_team(request.strip(), on_event=show)
            status.update(label="Готово", state="complete", expanded=False)

    run = state.get("last_run")
    if run:
        cols = st.columns(4)
        cols[0].metric("Чернеток", run.result.state.get("drafts", "—"))
        cols[1].metric("Викликів LLM", sum(run.result.llm_calls.values()))
        cols[2].metric("Токенів", run.result.tokens)
        cols[3].metric("Час, с", run.result.seconds)

        st.markdown(run.report)

        if run.openapi_yaml:
            st.subheader("Специфікація OpenAPI (YAML)")
            st.code(run.openapi_yaml, language="yaml")

        c1, c2 = st.columns(2)
        c1.download_button("Завантажити звіт .md", run.report, file_name="api_spec_report.md")
        if run.openapi_yaml:
            c2.download_button(
                "Завантажити openapi.yaml",
                run.openapi_yaml,
                file_name="openapi.yaml",
                mime="application/x-yaml",
            )

        st.subheader("Перевірка людиною")
        reviewer = st.text_input("Ваше ім'я")
        confirmed = st.checkbox("Я перевірив специфікацію, коди помилок і вимоги безпеки")
        if st.button(
            "Зберегти в Obsidian (Inbox)",
            disabled=not (confirmed and reviewer.strip()),
        ):
            path = service.save_spec(run, reviewer)
            st.success(f"Збережено: {path.name}. Переіндексуйте базу знань.")
        rating = st.feedback("thumbs", key=f"rate_{run.run_id}")
        if rating is not None:
            service.rate(run.run_id, positive=bool(rating))

with tab_history:
    summary = service.history.summary()
    cols = st.columns(4)
    cols[0].metric("Запусків", summary["runs"] or 0)
    cols[1].metric("Сер. викликів LLM", round(summary["avg_calls"] or 0, 1))
    cols[2].metric("Сер. час, с", round(summary["avg_seconds"] or 0, 1))
    share = summary["positive_share"]
    cols[3].metric("Позитивних оцінок", "—" if share is None else f"{share:.0%}")
    rows = service.history.list()
    if rows:
        frame = pd.DataFrame(rows)
        st.dataframe(frame, hide_index=True)
        st.download_button("Експорт CSV", frame.to_csv(index=False), file_name="runs.csv")
    else:
        st.caption("Запусків ще немає.")

with st.sidebar:
    st.header("Робоче місце розробника API")
    st.caption("Етап ЖЦ ПЗ: 3 Проєктування")
    st.metric("Запусків команди в сесії", f"{state.team_runs} / {MAX_TEAM_RUNS}")
    st.caption(f"Сховище Obsidian: {service.vault_name or 'не налаштовано'}")