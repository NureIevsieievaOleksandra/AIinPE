import os
import json
import environment
import sys
from typing import List, Dict, Any
from pydantic import BaseModel, Field
from google import genai
from google.genai import types
from dotenv import load_dotenv
from datetime import datetime

# Завантажуємо ключ з .env файлу
load_dotenv()
api_key = os.environ.get("GEMINI_API_KEY")

if not api_key:
    print("КРИТИЧНА ПОМИЛКА: Ключ GEMINI_API_KEY не знайдено. Перевір файл .env!")
    sys.exit(1)

# Використовуємо новий клієнт
client = genai.Client(api_key=api_key)

# 1. Стан агента (AgentState)
class AgentState(BaseModel):
    goal: str
    history: List[Dict[str, str]] = []


# 2. Контракт рішення у JSON
class AgentDecision(BaseModel):
    decision_summary: str = Field(description="Власні міркування агента щодо поточного стану та наступного кроку")
    action: str = Field(description="Назва дії для виконання (наприклад: lookup_http_status або finish)")
    arguments: Dict[str, Any] = Field(description="Словник аргументів для обраної дії")


# 3. Побудова системного промпту (Фінальна версія з правилами)
def build_prompt(state: AgentState) -> str:
    history_text = "\n".join([f"{item['role'].upper()}: {item['content']}" for item in state.history])

    return f"""Ти розумний AI-агент, який допомагає з кодами стану HTTP.
Твоя мета: {state.goal}

ПРАВИЛО 1: Ти ПОВИНЕН спочатку використати 'lookup_http_status' для КОЖНОГО коду, який згадується у меті, щоб отримати інформацію з бази. НЕ вигадуй відповіді з пам'яті.
ПРАВИЛО 2: Твоя відповідь має бути ВИКЛЮЧНО у форматі JSON. Нічого, крім JSON.

Доступні дії (action):
1. "lookup_http_status" - Отримує опис коду HTTP. 
   Обов'язковий аргумент: "status_code" (рядок, наприклад "400").
2. "finish" - Завершує роботу і видає фінальну порівняльну відповідь. 
   Обов'язковий аргумент: "answer" (рядок із твоєю детальною відповіддю).

Історія кроків:
{history_text if history_text else "Ще немає дій."}

ПРИКЛАД ДЛЯ ПОШУКУ (lookup):
{{
  "decision_summary": "Спочатку перевірю код 400 у базі.",
  "action": "lookup_http_status",
  "arguments": {{
    "status_code": "400"
  }}
}}

ПРИКЛАД ДЛЯ ФІНІШУ (finish):
{{
  "decision_summary": "Я перевірив усі коди, формую відповідь користувачу.",
  "action": "finish",
  "arguments": {{
    "answer": "Код 400 означає помилку клієнта, 401 - проблему з авторизацією, а 403..."
  }}
}}
"""


# 4. Компонент прийняття рішень
def llm_decide(state: AgentState) -> AgentDecision:
    prompt = build_prompt(state)
    print("   [⏳ Відправляю запит до Gemini API...]")

    # а також НЕ використовуємо response_schema, щоб API не обрізало arguments.
    response = client.models.generate_content(
        model='gemini-3.5-flash-lite',
        contents=prompt,
        config=types.GenerateContentConfig(
            response_mime_type="application/json",
            temperature=0.0
        )
    )

    decision_data = json.loads(response.text)
    return AgentDecision(**decision_data)


# 5. Валідатор з білим списком (Крок 6)
ALLOWED_ACTIONS = ["lookup_http_status", "finish"]

def validate_action(action: str, arguments: dict) -> str | None:
    if action not in ALLOWED_ACTIONS:
        return f"Error: Невідома дія '{action}'. Дозволені дії: {ALLOWED_ACTIONS}"
    if action == "lookup_http_status" and "status_code" not in arguments:
        return "Error: Відсутній обов'язковий аргумент 'status_code' для 'lookup_http_status'."
    if action == "finish" and "answer" not in arguments:
        return "Error: Відсутній обов'язковий аргумент 'answer' для 'finish'."
    return None


# 6. Диспетчер дій (Крок 6)
def dispatch_action(action: str, arguments: dict) -> str:
    if action == "lookup_http_status":
        return environment.lookup_http_status(arguments["status_code"])
    elif action == "finish":
        return arguments["answer"]
    return "Error: Диспетчер не зміг обробити дію."


def save_trace(trace_data: dict) -> str:
    """Зберігає трас виконання агента у папку traces/ у форматі JSON."""
    os.makedirs("traces", exist_ok=True)
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    filepath = os.path.join("traces", f"trace_{timestamp}.json")

    with open(filepath, "w", encoding="utf-8") as f:
        json.dump(trace_data, f, ensure_ascii=False, indent=2)

    print(f"\nТрейс збережено у файл: {filepath}]")
    return filepath


# 7. Цикл агента (Крок 7 + Трасування)
MAX_STEPS = 5


def run_agent(goal: str):
    state = AgentState(goal=goal)
    steps_log = []  # Сюди збираємо детальний лог кожного кроку
    print(f"Ціль: {goal}\n")

    for step in range(1, MAX_STEPS + 1):
        print(f"--- Крок {step} ---")
        step_record = {"step": step}

        try:
            decision = llm_decide(state)
        except Exception as e:
            observation = f"Помилка LLM: {str(e)}"
            state.history.append({"role": "system", "content": observation})
            print(observation)

            step_record["error"] = observation
            steps_log.append(step_record)
            continue

        print(f"Міркування: {decision.decision_summary}")
        print(f"Дія: {decision.action}")
        print(f"Аргументи: {decision.arguments}")

        step_record["decision_summary"] = decision.decision_summary
        step_record["action"] = decision.action
        step_record["arguments"] = decision.arguments

        state.history.append({
            "role": "assistant",
            "content": f"Виконую {decision.action} з {decision.arguments}"
        })

        validation_error = validate_action(decision.action, decision.arguments)

        if validation_error:
            observation = validation_error
            print(f"Спостереження (Помилка валідації): {observation}")
            step_record["observation"] = observation
            steps_log.append(step_record)
        else:
            if decision.action == "finish":
                final_answer = decision.arguments["answer"]
                print(f"\nФінальна відповідь: {final_answer}")

                step_record["observation"] = "Finished"
                steps_log.append(step_record)

                save_trace({
                    "goal": goal,
                    "timestamp": datetime.now().isoformat(),
                    "status": "success",
                    "total_steps": step,
                    "steps": steps_log,
                    "final_answer": final_answer
                })
                return final_answer

            observation = dispatch_action(decision.action, decision.arguments)
            print(f"Спостереження: {observation}")
            step_record["observation"] = observation
            steps_log.append(step_record)

        state.history.append({
            "role": "user",
            "content": f"Спостереження: {observation}"
        })

    print(f"\nАгент зупинено: досягнуто ліміт кроків (MAX_STEPS = {MAX_STEPS}).")
    save_trace({
        "goal": goal,
        "timestamp": datetime.now().isoformat(),
        "status": "max_steps_reached",
        "total_steps": MAX_STEPS,
        "steps": steps_log,
        "final_answer": "Error: Reached MAX_STEPS"
    })
    return "Error: Reached MAX_STEPS"


# 8. Базова лінія (Крок 8)
def one_shot_answer(goal: str) -> str:
    prompt = f"Answer the following question about HTTP status codes. Provide a direct answer.\nQuestion: {goal}"
    response = client.models.generate_content(
        model='gemini-3.5-flash-lite',
        contents=prompt
    )
    return response.text

if __name__ == "__main__":
    test_goal = "Коли повертати 400, 401 чи 403?"

    mode = "agent"
    if len(sys.argv) > 2 and sys.argv[1] == "--mode":
        mode = sys.argv[2]

    if mode == "oneshot":
        print("=== РЕЖИМ ONE-SHOT ===")
        print(one_shot_answer(test_goal))
    else:
        print("=== РЕЖИМ AGENT ===")
        run_agent(test_goal)