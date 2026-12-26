import subprocess
import time
import os
import sys

import pytest

playwright = pytest.importorskip("playwright.sync_api")


@pytest.fixture(scope="module")
def demo_url():
    env = os.environ.copy()
    env["PYTHONPATH"] = "."
    proc = subprocess.Popen(
        [
            sys.executable,
            "-m",
            "streamlit",
            "run",
            "tests/demo_app.py",
            "--server.port=8502",
            "--server.headless=true",
        ],
        env=env,
    )
    time.sleep(3)
    yield "http://localhost:8502"
    proc.terminate()
    proc.wait(timeout=5)


def test_demo_e2e_flow(demo_url):
    with playwright.sync_playwright() as p:
        browser = p.chromium.launch()
        page = browser.new_page()
        page.goto(demo_url, wait_until="networkidle")

        chat_input = page.get_by_placeholder("Запитайте про стандарти REST API")
        chat_input.fill("Який код стану для створення ресурсу?")
        chat_input.press("Enter")
        page.get_by_text("201 Created").first.wait_for(timeout=15000)

        page.get_by_role("tab", name="Команда агентів").click()
        page.get_by_label("Опис REST API або нової функції").fill(
            "Сервіс бронювання переговорних кімнат."
        )
        page.get_by_role("button", name="Запустити команду").click()
        page.get_by_text("openapi:").first.wait_for(timeout=20000)

        page.get_by_label("Ваше ім'я").fill("Євсєєва")
        page.get_by_text("Я перевірив специфікацію, коди помилок і вимоги безпеки").click(force=True)
        page.get_by_role("button", name="Зберегти в Obsidian (Inbox)").click()
        page.get_by_text("Збережено:").first.wait_for(timeout=10000)

        browser.close()