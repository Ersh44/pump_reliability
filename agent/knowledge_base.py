from calculations.base import PumpData


EXPLANATIONS = {
    "mtbf": (
        "**MTBF (Mean Time Between Failures)** — средняя наработка между отказами.\n"
        "Показывает, сколько часов в среднем работает узел или система до возникновения отказа.\n"
        "Чем выше MTBF — тем надёжнее оборудование.\n"
        "Для насосов типичные значения: подшипники — 8000–15000 ч, корпус — 30000–50000 ч."
    ),
    "mttr": (
        "**MTTR (Mean Time To Repair)** — среднее время восстановления после отказа.\n"
        "Включает: время диагностики, разборки, ремонта, сборки и проверки.\n"
        "Чем ниже MTTR — тем быстрее насос возвращается в работу."
    ),
    "p(t)": (
        "**P(t) — вероятность безотказной работы** за заданный интервал времени.\n"
        "Показывает, с какой вероятностью насос проработает t часов без отказа.\n"
        "P(t) = 0.95 означает, что за заданный интервал 95 насосов из 100 не откажут."
    ),
    "k_г": (
        "**K_г — коэффициент готовности**.\n"
        "Доля времени, в течение которого насос работоспособен.\n"
        "K_г = MTBF / (MTBF + MTTR).\n"
        "Чем ближе к 1, тем выше доступность оборудования."
    ),
    "вейбулл": (
        "**Распределение Вейбулла** — модель для анализа наработок до отказа.\n"
        "- **β (форма) < 1**: ранние отказы (дефекты изготовления, приработка).\n"
        "- **β ≈ 1**: случайные отказы (не зависят от возраста).\n"
        "- **β > 1**: износ (чем выше β, тем быстрее деградация).\n"
        "- **α (характеристическое время)**: наработка, при которой откажет ~63% элементов."
    ),
    "λ": (
        "**λ — интенсивность отказов** (1/ч).\n"
        "Показывает, сколько отказов происходит в единицу времени.\n"
        "Для экспоненциального закона MTBF = 1/λ.\n"
        "Типичные значения: 10⁻⁵–10⁻⁶ 1/ч для качественных узлов."
    ),
    "резервирование": (
        "**Резервирование** — повышение надёжности за счёт дублирования узлов.\n"
        "- **Горячий резерв**: резервный элемент работает одновременно с основным.\n"
        "- **Холодный резерв**: резерв включается только при отказе основного.\n"
        "- **Схема 2+1**: 2 рабочих + 1 резервный (при отказе любого — система работает)."
    ),
}


def explain_term(term: str) -> str:
    term_lower = term.lower().strip()
    for key, explanation in EXPLANATIONS.items():
        if key in term_lower or term_lower in key:
            return explanation
    return (
        "Я — встроенный эксперт по надёжности. "
        "Я могу объяснить следующие термины: MTBF, MTTR, P(t), K_г, "
        "распределение Вейбулла, λ (интенсивность отказов), резервирование. "
        "А для полного анализа результатов подключите Ollama "
        "(см. раздел «🤖 ИИ-агент» → инструкция по установке)."
    )


def fallback_analyze(data: PumpData, results: dict) -> str:
    lines = []

    if "probabilistic" in results:
        pr = results["probabilistic"]
        lines.append("### Вероятностный метод")
        lines.append(f"- Интенсивность отказов системы: {pr['lambda_system']:.6f} 1/ч")
        lines.append(f"- MTBF: {pr['mtbf_system']:.1f} ч")
        lines.append(f"- P(t) на интервале {pr['interval']:.0f} ч: {pr['p_t_system']:.6f}")
        lines.append(f"- K_г: {pr['readiness_system']:.4f}")

        if pr["meets_requirements"]["probability"]:
            lines.append("✅ P(t) соответствует требованиям.")
        else:
            lines.append("❌ P(t) НЕ соответствует требованиям.")

        if pr["meets_requirements"]["readiness"]:
            lines.append("✅ K_г соответствует требованиям.")
        else:
            lines.append("❌ K_г НЕ соответствует требованиям.")

        # Критичные узлы
        worst = None
        for ur in pr.get("unit_results", []):
            if worst is None or ur["p_t"] < worst["p_t"]:
                worst = ur
        if worst:
            lines.append(f"\nНаименее надёжный узел: **{worst['name']}** "
                         f"(P(t) = {worst['p_t']:.4f}, MTBF = {worst['mtbf']:.1f} ч)")
    else:
        lines.append("Вероятностный метод не выполнялся.")

    if "weibull" in results:
        wb = results["weibull"]
        if wb.get("has_data"):
            lines.append(f"\n### Анализ Вейбулла")
            lines.append(f"- α = {wb['alpha']:.2f} ч, β = {wb['beta']:.4f}")
            lines.append(f"- Режим: {wb['regime']}")
            if wb["beta"] > 1:
                lines.append("⚠ Обнаружен износ (β > 1). Рекомендуется плановая замена.")
            elif wb["beta"] < 1:
                lines.append("ℹ Доминирует приработка (β < 1). Возможны дефекты изготовления.")
            else:
                lines.append("ℹ Случайные отказы (β ≈ 1).")
        else:
            lines.append("\n### Анализ Вейбулла")
            lines.append("Недостаточно данных (нужно минимум 2 наработки до отказа).")

    if "readiness" in results:
        ra = results["readiness"]
        lines.append(f"\n### Коэффициент готовности")
        lines.append(f"- K_г системы: {ra['system_readiness']:.4f}")
        lines.append(f"- Суммарный простой: {ra['total_downtime']:.1f} ч")
        lines.append(f"- Суммарная работа: {ra['total_work_time']:.1f} ч")
        if ra["meets_requirements"]:
            lines.append("✅ K_г соответствует требованиям.")
        else:
            lines.append("❌ K_г НЕ соответствует требованиям.")

    if "block_diagram" in results:
        bd = results["block_diagram"]
        lines.append(f"\n### Блок-схемы надёжности")
        lines.append(f"- P системы: {bd['system_reliability']:.6f}")
        lines.append(f"- Схема: {bd['connection']}")

    if "redundancy" in results:
        rd = results["redundancy"]
        lines.append(f"\n### Резервирование")
        for ur in rd.get("unit_results", []):
            lines.append(f"- {ur['name']}: одиночный={ur['p_single']:.4f}, "
                        f"горячий 2+1={ur['p_hot_2']:.4f} (+{ur['improvement_hot_2_pct']:.0f}%)")

    if "expert" in results:
        ex = results["expert"]
        lines.append(f"\n### Экспертные оценки")
        lines.append(f"- Средняя P(t): {ex['system_p']:.4f}")
        if ex["meets_requirements"]:
            lines.append("✅ Требование выполнено.")
        else:
            lines.append("❌ Требование НЕ выполнено.")

    return "\n".join(lines)


def fallback_recommend(data: PumpData, results: dict) -> str:
    recs = []

    if "probabilistic" in results:
        pr = results["probabilistic"]
        if not pr["meets_requirements"]["probability"]:
            recs.append("1. **Повысить P(t)** — рассмотреть резервирование наиболее критичных узлов "
                        "(с минимальным P(t)) или замену на более надёжные комплектующие.")
        if not pr["meets_requirements"]["readiness"]:
            recs.append("2. **Повысить K_г** — сократить время восстановления (MTTR) за счёт "
                        "наличия запчастей на складе, обучения персонала, средств диагностики.")

        if pr.get("unit_results"):
            worst = min(pr["unit_results"], key=lambda u: u["p_t"])
            recs.append(f"3. **Критический узел: {worst['name']}** — "
                        f"P(t) = {worst['p_t']:.4f}. Рекомендуется добавить резерв "
                        f"или заменить на более надёжный аналог.")

    if "weibull" in results:
        wb = results["weibull"]
        if wb.get("has_data") and wb["beta"] > 1:
            recs.append(f"4. **Плановая замена** — β = {wb['beta']:.2f} > 1, режим износа. "
                        f"Рекомендуется плановая замена с интервалом, "
                        f"определяемым по кривой P(t).")

    if "readiness" in results:
        ra = results["readiness"]
        if not ra["meets_requirements"]:
            if ra.get("unit_results"):
                worst_kg = min(ra["unit_results"], key=lambda u: u["k_g"])
                recs.append(f"5. **Узел {worst_kg['name']}** — самый низкий "
                            f"K_г = {worst_kg['k_g']:.4f} (MTBF={worst_kg['mtbf']:.0f} ч, "
                            f"MTTR={worst_kg['mttr']:.1f} ч). Сократите MTTR или увеличьте MTBF.")

    if not recs:
        recs.append("✅ Все требования к надёжности выполняются. Для дальнейшего повышения "
                    "можно рассмотреть: оптимизацию графика ТО, мониторинг вибрации, "
                    "внедрение системы прогнозирования отказов.")

    return "\n".join(recs)
