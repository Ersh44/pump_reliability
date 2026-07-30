import streamlit as st
import plotly.graph_objects as go
import plotly.express as px
import pandas as pd
import numpy as np


def render_probabilistic_results(result: dict):
    st.subheader("Вероятностный метод")

    c1, c2, c3, c4 = st.columns(4)
    c1.metric("λ (системы)", f"{result['lambda_system']:.6f} 1/ч")
    c2.metric("MTBF", f"{result['mtbf_system']:.1f} ч")
    c3.metric("P(t)", f"{result['p_t_system']:.6f}")
    c4.metric("K_г", f"{result['readiness_system']:.4f}")

    req = result["meets_requirements"]
    if req["probability"]:
        st.success(f"P(t) = {result['p_t_system']:.4f} ≥ требуемых {result.get('interval', 0):.0f} ч — ТРЕБОВАНИЕ ВЫПОЛНЕНО")
    else:
        st.error(f"P(t) = {result['p_t_system']:.4f} — ТРЕБОВАНИЕ НЕ ВЫПОЛНЕНО")

    if req["readiness"]:
        st.success(f"K_г = {result['readiness_system']:.4f} — ТРЕБОВАНИЕ ВЫПОЛНЕНО")
    else:
        st.error(f"K_г = {result['readiness_system']:.4f} — ТРЕБОВАНИЕ НЕ ВЫПОЛНЕНО")

    if result["unit_results"]:
        st.markdown("**Параметры по узлам:**")
        df = pd.DataFrame(result["unit_results"])
        df.columns = ["Узел", "λ (1/ч)", "MTBF (ч)", "P(t)", "MTTR (ч)"]
        df["λ (1/ч)"] = df["λ (1/ч)"].map(lambda x: f"{x:.6f}")
        df["MTBF (ч)"] = df["MTBF (ч)"].map(lambda x: f"{x:.1f}")
        df["P(t)"] = df["P(t)"].map(lambda x: f"{x:.6f}")
        df["MTTR (ч)"] = df["MTTR (ч)"].map(lambda x: f"{x:.1f}")
        st.dataframe(df, hide_index=True, use_container_width=True)

    if len(result["t_array"]) > 0:
        fig = go.Figure()
        fig.add_trace(go.Scatter(
            x=result["t_array"], y=result["p_array"],
            mode="lines", name="P(t)",
            line=dict(color="royalblue", width=2),
        ))
        if result["unit_results"]:
            colors = px.colors.qualitative.Set2
            for i, ur in enumerate(result["unit_results"]):
                if ur["lambda"] > 0:
                    p_u = np.exp(-ur["lambda"] * result["t_array"])
                    fig.add_trace(go.Scatter(
                        x=result["t_array"], y=p_u,
                        mode="lines", name=ur["name"],
                        line=dict(color=colors[i % len(colors)], dash="dash"),
                    ))
        fig.update_layout(
            title="Вероятность безотказной работы P(t)",
            xaxis_title="Время t (ч)",
            yaxis_title="P(t)",
            yaxis=dict(range=[0, 1.05]),
            legend=dict(x=0.01, y=0.99),
            height=450,
        )
        st.plotly_chart(fig, use_container_width=True)


def render_block_diagram_results(result: dict):
    st.subheader("Метод блок-схем надёжности")
    st.metric("P_сист", f"{result['system_reliability']:.6f}")
    st.caption(f"Схема соединения: {result['connection']}")

    if result["blocks"]:
        df = pd.DataFrame(result["blocks"])
        df.columns = ["Узел", "P_базовая", "Резерв", "Всего элементов", "P_эффективная", "Тип"]
        df["P_базовая"] = df["P_базовая"].map(lambda x: f"{x:.6f}")
        df["P_эффективная"] = df["P_эффективная"].map(lambda x: f"{x:.6f}")
        st.dataframe(df, hide_index=True, use_container_width=True)


def render_weibull_results(result: dict):
    st.subheader("Анализ распределения Вейбулла")

    if not result["has_data"]:
        st.warning("Недостаточно данных для анализа (нужно минимум 2 наработки до отказа)")
        return

    c1, c2, c3 = st.columns(3)
    c1.metric("α (характеристическое время)", f"{result['alpha']:.2f} ч")
    c2.metric("β (форм-й параметр)", f"{result['beta']:.4f}")
    c3.metric("MTBF", f"{result['mtbf']:.1f} ч")

    st.info(f"**Режим:** {result['regime']}")

    if result["beta"] > 1:
        st.write(f"β = {result['beta']:.2f} > 1 → доминирует **износ**. Рекомендуется плановая замена.")
    elif result["beta"] < 1:
        st.write(f"β = {result['beta']:.2f} < 1 → доминирует **приработка / дефекты изготовления**.")
    else:
        st.write(f"β ≈ 1 → **случайные отказы** (не зависят от возраста).")

    if len(result["t_array"]) > 0:
        fig = go.Figure()
        fig.add_trace(go.Scatter(
            x=result["t_array"], y=result["p_array"],
            mode="lines", name="P(t)",
            line=dict(color="green", width=2),
        ))
        fig.update_layout(
            title="P(t) — Распределение Вейбулла",
            xaxis_title="Время t (ч)",
            yaxis_title="P(t)",
            yaxis=dict(range=[0, 1.05]),
            height=400,
        )
        st.plotly_chart(fig, use_container_width=True)

    if len(result["hazard_array"]) > 0:
        fig2 = go.Figure()
        fig2.add_trace(go.Scatter(
            x=result["t_array"], y=result["hazard_array"],
            mode="lines", name="λ(t)",
            line=dict(color="red", width=2),
        ))
        fig2.update_layout(
            title="λ(t) — Интенсивность отказов",
            xaxis_title="Время t (ч)",
            yaxis_title="λ(t) (1/ч)",
            height=400,
        )
        st.plotly_chart(fig2, use_container_width=True)


def render_redundancy_results(result: dict):
    st.subheader("Анализ резервирования")

    if not result["unit_results"]:
        st.info("Нет данных по узлам для анализа резервирования")
        return

    for ur in result["unit_results"]:
        with st.expander(ur["name"], expanded=True):
            c1, c2, c3, c4 = st.columns(4)
            c1.metric("Одиночный", f"{ur['p_single']:.6f}")
            c2.metric("Горячий 2+1", f"{ur['p_hot_2']:.6f}")
            c3.metric("Горячий 3+2", f"{ur['p_hot_3']:.6f}")
            c4.metric("Холодный 2+1", f"{ur['p_cold_2']:.6f}")

            st.write(f"Увеличение MTBF при резерве 2+1: **+{ur['improvement_hot_2_pct']:.1f}%**")

    names = [ur["name"] for ur in result["unit_results"]]
    p_single = [ur["p_single"] for ur in result["unit_results"]]
    p_hot2 = [ur["p_hot_2"] for ur in result["unit_results"]]
    p_hot3 = [ur["p_hot_3"] for ur in result["unit_results"]]

    fig = go.Figure(data=[
        go.Bar(name="Одиночный", x=names, y=p_single, marker_color="lightcoral"),
        go.Bar(name="Горячий 2+1", x=names, y=p_hot2, marker_color="royalblue"),
        go.Bar(name="Горячий 3+2", x=names, y=p_hot3, marker_color="green"),
    ])
    fig.update_layout(
        title="Сравнение надёжности: одиночный vs резервирование",
        barmode="group",
        yaxis_title="P(t)",
        yaxis=dict(range=[0, 1.05]),
        height=450,
    )
    st.plotly_chart(fig, use_container_width=True)


def render_readiness_results(result: dict):
    st.subheader("Анализ коэффициента готовности")

    st.metric("K_г (системы)", f"{result['system_readiness']:.4f}")

    if result["meets_requirements"]:
        st.success("Требуемый K_г — ВЫПОЛНЕНО")
    else:
        st.error("Требуемый K_г — НЕ ВЫПОЛНЕНО")

    c1, c2 = st.columns(2)
    c1.metric("Суммарное время простоя", f"{result['total_downtime']:.1f} ч")
    c2.metric("Суммарное время работы", f"{result['total_work_time']:.1f} ч")

    if result["unit_results"]:
        df = pd.DataFrame(result["unit_results"])
        df.columns = ["Узел", "λ", "MTBF", "MTTR", "K_г", "Ожид.отказов", "Ожид.простой", "Доступное время"]
        df["K_г"] = df["K_г"].map(lambda x: f"{x:.4f}")
        df["λ"] = df["λ"].map(lambda x: f"{x:.6f}")
        df["MTBF"] = df["MTBF"].map(lambda x: f"{x:.1f}")
        df["MTTR"] = df["MTTR"].map(lambda x: f"{x:.1f}")
        df["Ожид.отказов"] = df["Ожид.отказов"].map(lambda x: f"{x:.2f}")
        df["Ожид.простой"] = df["Ожид.простой"].map(lambda x: f"{x:.1f}")
        df["Доступное время"] = df["Доступное время"].map(lambda x: f"{x:.1f}")
        st.dataframe(df, hide_index=True, use_container_width=True)

    if result["unit_results"]:
        fig = go.Figure(data=[
            go.Bar(
                x=[ur["name"] for ur in result["unit_results"]],
                y=[ur["k_g"] for ur in result["unit_results"]],
                marker_color="steelblue",
                text=[f"{ur['k_g']:.4f}" for ur in result["unit_results"]],
                textposition="auto",
            )
        ])
        fig.update_layout(
            title="Коэффициент готовности по узлам",
            yaxis_title="K_г",
            yaxis=dict(range=[0, 1.05]),
            height=400,
        )
        st.plotly_chart(fig, use_container_width=True)


def render_expert_results(result: dict):
    st.subheader("Метод экспертных оценок")
    st.metric("P (системы, средняя)", f"{result['system_p']:.4f}")

    if result["meets_requirements"]:
        st.success("Требуемая надёжность — ВЫПОЛНЕНО")
    else:
        st.error("Требуемая надёжность — НЕ ВЫПОЛНЕНО")

    for ur in result["unit_results"]:
        with st.expander(f"{ur['name']} — общий балл: {ur['total_score']}/{ur['max_score']}"):
            st.write(f"**Средний балл:** {ur['avg_score']:.2f}")
            st.write(f"**P (надёжность):** {ur['p_reliability']:.4f}")
            st.write(f"**MTBF (оценка):** {ur['mtbf']:.1f} ч")

            criteria_df = pd.DataFrame(ur["criteria"])
            criteria_df.columns = ["Критерий", "Оценка", "Максимум"]
            st.dataframe(criteria_df, hide_index=True, use_container_width=True)

    if result["unit_results"]:
        criteria_names = [c["name"] for ur in result["unit_results"] for c in ur["criteria"]]
        scores_vals = [c["score"] for ur in result["unit_results"] for c in ur["criteria"]]
        if result["unit_results"]:
            n_criteria = len(result["unit_results"][0]["criteria"])
            avg_scores = [0.0] * n_criteria
            for ur in result["unit_results"]:
                for j, c in enumerate(ur["criteria"]):
                    avg_scores[j] += c["score"]
            avg_scores = [s / len(result["unit_results"]) for s in avg_scores]
            crit_names = [c["name"] for c in result["unit_results"][0]["criteria"]]

            fig = go.Figure(data=[go.Scatterpolar(
                r=avg_scores + [avg_scores[0]],
                theta=crit_names + [crit_names[0]],
                fill="toself",
                name="Средние оценки",
            )])
            fig.update_layout(
                title="Радарная диаграмма экспертных оценок",
                polar=dict(radialaxis=dict(visible=True, range=[0, 5])),
                height=500,
            )
            st.plotly_chart(fig, use_container_width=True)
