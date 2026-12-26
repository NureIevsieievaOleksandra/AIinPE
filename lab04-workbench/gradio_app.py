import gradio as gr
import pandas as pd

from workbench.service import build_service

service = build_service()
last_run_holder = {"run": None}


def ask_kb(message: str, history: list):
    ans = service.ask(message)
    sources = "\n".join(f"- [{s['label']}]({s['url']})" for s in ans.sources)
    reply = ans.linked_text + (f"\n\n**Джерела:**\n{sources}" if sources else "")
    return reply


def run_team_ui(request: str):
    if not request.strip():
        return "Введіть опис API.", ""
    run = service.run_team(request.strip())
    last_run_holder["run"] = run
    return run.report, run.openapi_yaml


def save_spec_ui(reviewer: str, confirmed: bool):
    run = last_run_holder.get("run")
    if not run:
        return "Спочатку запустіть команду агентів."
    if not confirmed or not reviewer.strip():
        return "Вкажіть ім'я та підтвердьте перевірку."
    path = service.save_spec(run, reviewer)
    return f"Збережено в Obsidian (Inbox): {path.name}"


def load_history():
    rows = service.history.list()
    return pd.DataFrame(rows) if rows else pd.DataFrame()


with gr.Blocks(title="Робоче місце розробника API (Gradio)") as demo:
    gr.Markdown("# Робоче місце розробника API (Gradio)\nЕтап ЖЦ ПЗ: 3 Проєктування")

    with gr.Tab("Питання до бази знань"):
        gr.ChatInterface(fn=ask_kb)

    with gr.Tab("Команда агентів"):
        req = gr.Textbox(label="Опис REST API", lines=4)
        btn = gr.Button("Запустити команду")
        report_out = gr.Markdown(label="Звіт")
        yaml_out = gr.Code(label="OpenAPI YAML", language="yaml")
        btn.click(run_team_ui, inputs=req, outputs=[report_out, yaml_out])

        with gr.Row():
            reviewer = gr.Textbox(label="Ваше ім'я")
            confirmed = gr.Checkbox(label="Я перевірив специфікацію")
        save_btn = gr.Button("Зберегти в Obsidian (Inbox)")
        save_status = gr.Textbox(label="Статус збереження", interactive=False)
        save_btn.click(save_spec_ui, inputs=[reviewer, confirmed], outputs=save_status)

    with gr.Tab("Історія і метрики"):
        refresh = gr.Button("Оновити історію")
        table = gr.Dataframe()
        refresh.click(load_history, outputs=table)

if __name__ == "__main__":
    demo.launch(server_name="127.0.0.1", server_port=7860)