"""CLI-агент для анализа отказоустойчивости насоса.

Использование:
    # Интерактивный режим
    python -m cli.agent --data export.json

    # Однострочный запрос
    python -m cli.agent --data export.json --query "Что можно улучшить?"

    # Загрузка из stdin
    python -m cli.agent < export.json
"""

import argparse
import json
import sys
import os

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from agent.llm_client import is_available, ask, list_models
from agent.prompt_builder import build_context, detect_mode
from agent.prompts import SYSTEM_PROMPT, ANALYSIS_PROMPT, RECOMMEND_PROMPT, EXPLAIN_SYSTEM
from agent.knowledge_base import fallback_analyze, fallback_recommend, explain_term


def load_data(path: str) -> dict:
    if path == "-":
        return json.load(sys.stdin)
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def make_user_prompt(query: str, context: str, mode: str) -> str:
    if mode == "analysis":
        return f"Данные насоса и результаты расчёта ниже.\n\n{context}\n\n{ANALYSIS_PROMPT}"
    if mode == "recommend":
        return f"Данные насоса и результаты расчёта ниже.\n\n{context}\n\n{RECOMMEND_PROMPT}"
    return f"Данные насоса и результаты расчёта:\n\n{context}\n\nВопрос пользователя: {query}"


def handle_query(data: dict, query: str) -> str:
    if not data:
        return "Нет данных. Укажите --data или передайте JSON через stdin."

    context = data.get("_context", "")
    mode = detect_mode(query)

    if query.lower().startswith("что такое") or query.lower().startswith("объясни"):
        return explain_term(query)

    if not is_available():
        if mode == "analysis":
            return "Ollama не запущен. Использую встроенный анализ:\n\n" + fallback_analyze(None, data.get("results", {}))
        if mode == "recommend":
            return "Ollama не запущен. Использую встроенные рекомендации:\n\n" + fallback_recommend(None, data.get("results", {}))
        return fallback_basic(query, data)

    system = SYSTEM_PROMPT
    if mode == "explain":
        system = EXPLAIN_SYSTEM

    user = make_user_prompt(query, context, mode) if context else query

    response = ""
    for chunk in ask(system, user):
        response += chunk
        print(chunk, end="", flush=True)
    print()
    return response.strip()


def fallback_basic(query: str, data: dict) -> str:
    results = data.get("results", {})
    q = query.lower()

    if any(w in q for w in ["анализ", "проанализируй", "результат"]):
        return "Ollama не запущен. Встроенный анализ:\n\n" + fallback_analyze(None, results)
    if any(w in q for w in ["рекомендац", "улучш", "что делать"]):
        return "Ollama не запущен. Встроенные рекомендации:\n\n" + fallback_recommend(None, results)
    if any(w in q for w in ["что такое", "объясни"]):
        return explain_term(query)

    return (
        "Ollama не запущен. Доступные функции:\n"
        "- Спросите «проанализируй результаты» — встроенный анализ\n"
        "- Спросите «рекомендации» — встроенные рекомендации\n"
        "- Спросите «что такое MTBF» — объяснение термина\n"
        "- Или установите Ollama для полноценного ИИ-агента"
    )


def interactive(data: dict):
    print("🤖 ИИ-агент анализа отказоустойчивости насоса")
    print("Введите 'exit' или 'quit' для выхода.\n")

    if not is_available():
        print("⚠ Ollama не запущен — используется встроенный анализ.")
    else:
        models = list_models()
        if models:
            print(f"Доступные модели: {', '.join(models)}")
    print()

    while True:
        try:
            query = input("> ").strip()
        except (EOFError, KeyboardInterrupt):
            print()
            break

        if not query:
            continue
        if query.lower() in ("exit", "quit", "q"):
            break

        result = handle_query(data, query)
        print()
        print(result)
        print()


def main():
    parser = argparse.ArgumentParser(description="ИИ-агент анализа отказоустойчивости насоса")
    parser.add_argument("--data", "-d", help="Путь к JSON-файлу с данными (-- для stdin)")
    parser.add_argument("--query", "-q", help="Однострочный запрос (без интерактива)")
    args = parser.parse_args()

    data = {}
    if args.data:
        data = load_data(args.data)
    elif not sys.stdin.isatty():
        data = json.load(sys.stdin)

    if args.query:
        result = handle_query(data, args.query)
        print(result)
    else:
        interactive(data)


if __name__ == "__main__":
    main()
