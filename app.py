import sys
import os
sys.path.insert(0, os.path.dirname(__file__))

import streamlit as st
from calculations.base import PumpData
from calculations.probabilistic import run_probabilistic
from calculations.block_diagram import build_block_diagram, calc_system_reliability_curve
from calculations.weibull import run_weibull_analysis
from calculations.redundancy import calc_redundancy_analysis
from calculations.readiness import calc_readiness_analysis
from calculations.expert import run_expert_analysis
from ui.input_form import (
    render_all_input, render_expert_form,
)
from ui.results_display import (
    render_probabilistic_results, render_block_diagram_results,
    render_weibull_results, render_redundancy_results,
    render_readiness_results, render_expert_results,
)
from report.pdf_generator import generate_pdf
from agent.llm_client import is_available, ask
from agent.prompt_builder import build_context, build_context_json, detect_mode
from agent.prompts import SYSTEM_PROMPT, ANALYSIS_PROMPT, RECOMMEND_PROMPT, EXPLAIN_SYSTEM
from agent.knowledge_base import fallback_analyze, fallback_recommend, explain_term

st.set_page_config(
    page_title="Расчёт отказоустойчивости насоса",
    page_icon="⚙️",
    layout="wide",
)

st.title("⚙️ Расчёт отказоустойчивости насоса")

if "pump_data" not in st.session_state:
    st.session_state.pump_data = PumpData()
if "results" not in st.session_state:
    st.session_state.results = {}
if "expert_scores" not in st.session_state:
    st.session_state.expert_scores = {}
if "chat_history" not in st.session_state:
    st.session_state.chat_history = []
if "context_built" not in st.session_state:
    st.session_state.context_built = ""
if "context_json" not in st.session_state:
    st.session_state.context_json = ""

tab_input, tab_methods, tab_results, tab_report, tab_agent = st.tabs([
    "📋 Ввод данных",
    "🔧 Выбор методов",
    "📊 Результаты",
    "📄 Отчёт (PDF)",
    "🤖 ИИ-агент",
])

with tab_input:
    render_all_input(st.session_state.pump_data)

with tab_methods:
    st.subheader("Выберите методы расчёта")

    methods = {}
    c1, c2 = st.columns(2)
    with c1:
        methods["probabilistic"] = st.checkbox("Вероятностный метод", value=True)
        methods["block_diagram"] = st.checkbox("Метод блок-схем надёжности", value=True)
        methods["weibull"] = st.checkbox("Анализ распределения Вейбулла", value=True)
    with c2:
        methods["redundancy"] = st.checkbox("Анализ резервирования", value=True)
        methods["readiness"] = st.checkbox("Коэффициент готовности", value=True)
        methods["expert"] = st.checkbox("Метод экспертных оценок", value=False)

    st.session_state.selected_methods = methods

    if methods["expert"]:
        st.divider()
        st.session_state.expert_scores = render_expert_form()

    st.divider()
    if st.button("🚀 Запустить расчёт", type="primary", use_container_width=True):
        data = st.session_state.pump_data
        results = {}

        if methods.get("probabilistic"):
            with st.spinner("Вероятностный метод..."):
                results["probabilistic"] = run_probabilistic(data)

        if methods.get("block_diagram"):
            with st.spinner("Метод блок-схем..."):
                t = data.requirements.analysis_interval
                bd = build_block_diagram(data, t)
                results["block_diagram"] = bd

        if methods.get("weibull"):
            with st.spinner("Анализ Вейбулла..."):
                results["weibull"] = run_weibull_analysis(data)

        if methods.get("redundancy"):
            with st.spinner("Анализ резервирования..."):
                results["redundancy"] = calc_redundancy_analysis(data)

        if methods.get("readiness"):
            with st.spinner("Коэффициент готовности..."):
                results["readiness"] = calc_readiness_analysis(data)

        if methods.get("expert"):
            with st.spinner("Экспертные оценки..."):
                results["expert"] = run_expert_analysis(
                    data, st.session_state.expert_scores)

        st.session_state.results = results
        st.success("✅ Расчёт завершён! Перейдите на вкладку «Результаты»")

with tab_results:
    results = st.session_state.results
    if not results:
        st.info("Выполните расчёт на вкладке «Выбор методов»")
    else:
        if "probabilistic" in results:
            render_probabilistic_results(results["probabilistic"])
            st.divider()

        if "block_diagram" in results:
            render_block_diagram_results(results["block_diagram"])
            st.divider()

        if "weibull" in results:
            render_weibull_results(results["weibull"])
            st.divider()

        if "redundancy" in results:
            render_redundancy_results(results["redundancy"])
            st.divider()

        if "readiness" in results:
            render_readiness_results(results["readiness"])
            st.divider()

        if "expert" in results:
            render_expert_results(results["expert"])

with tab_report:
    st.subheader("Формирование PDF-отчёта")

    if not st.session_state.results:
        st.info("Сначала выполните расчёт на вкладке «Выбор методов»")
    else:
        st.write("Отчёт будет включать:")
        st.markdown("""
        - Характеристики насоса
        - Условия эксплуатации
        - Список узлов с параметрами надёжности
        - Результаты расчёта по всем выбранным методам
        - Графики P(t), λ(t)
        - Выводы и рекомендации
        """)

        if st.button("📥 Сформировать и скачать PDF", type="primary"):
            with st.spinner("Генерация PDF-отчёта..."):
                data = st.session_state.pump_data
                results = st.session_state.results
                pdf_bytes = generate_pdf(data, results)

            st.download_button(
                label="📥 Скачать PDF-отчёт",
                data=pdf_bytes,
                file_name="pump_reliability_report.pdf",
                mime="application/pdf",
            )
            st.success("PDF готов к скачиванию!")

with tab_agent:
    st.subheader("🤖 ИИ-агент анализа отказоустойчивости")

    results = st.session_state.results
    data = st.session_state.pump_data

    if not results:
        st.info("Сначала выполните расчёт на вкладке «🔧 Выбор методов»")

    if results:
        context = build_context(data, results)
        st.session_state.context_built = context
        st.session_state.context_json = build_context_json(data, results)

        col1, col2 = st.columns([3, 1])

        with col2:
            st.download_button(
                label="📥 Экспорт данных (JSON)",
                data=st.session_state.context_json,
                file_name="pump_data_export.json",
                mime="application/json",
                use_container_width=True,
            )

            ollama_ok = is_available()
            if ollama_ok:
                st.success("✅ Ollama подключён")
            else:
                st.warning("⚠ Ollama не запущен. Работает встроенный анализ.")
                with st.expander("Как установить Ollama"):
                    st.markdown("""
                    **Linux:**
                    ```bash
                    curl -fsSL https://ollama.com/install.sh | sh
                    ollama pull qwen2.5:7b
                    ollama serve
                    ```
                    **macOS:** Скачайте с [ollama.com](https://ollama.com)
                    **Windows:** Скачайте с [ollama.com](https://ollama.com)

                    После установки и запуска сервера перезагрузите эту страницу.
                    """)

        with col1:
            chat_container = st.container()
            with chat_container:
                for msg in st.session_state.chat_history:
                    with st.chat_message(msg["role"]):
                        st.markdown(msg["content"])

        if query := st.chat_input("Задайте вопрос о надёжности насоса..."):
            st.session_state.chat_history.append({"role": "user", "content": query})

            with chat_container:
                with st.chat_message("user"):
                    st.markdown(query)

            with st.chat_message("assistant"):
                mode = detect_mode(query)
                context = st.session_state.context_built

                if mode == "explain":
                    reply = explain_term(query)
                    st.markdown(reply)
                elif ollama_ok:
                    system = SYSTEM_PROMPT if mode != "explain" else EXPLAIN_SYSTEM
                    if mode == "analysis":
                        user_prompt = f"{context}\n\n{ANALYSIS_PROMPT}"
                    elif mode == "recommend":
                        user_prompt = f"{context}\n\n{RECOMMEND_PROMPT}"
                    else:
                        user_prompt = f"{context}\n\nВопрос пользователя: {query}"

                    response_placeholder = st.empty()
                    full_response = ""
                    for chunk in ask(system, user_prompt):
                        full_response += chunk
                        response_placeholder.markdown(full_response + "▌")
                    response_placeholder.markdown(full_response)
                    reply = full_response
                else:
                    if mode == "analysis":
                        reply = "Ollama не запущен. Встроенный анализ:\n\n" + fallback_analyze(data, results)
                    elif mode == "recommend":
                        reply = "Ollama не запущен. Встроенные рекомендации:\n\n" + fallback_recommend(data, results)
                    else:
                        reply = explain_term(query) if any(w in query.lower() for w in ["что такое", "объясни"]) else (
                            "Ollama не запущен. Установите его для полноценного ИИ-агента, "
                            "или спросите «проанализируй результаты» или «рекомендации».")
                    st.markdown(reply)

                st.session_state.chat_history.append({"role": "assistant", "content": reply})
