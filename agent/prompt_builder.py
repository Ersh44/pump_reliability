import io
import json
from datetime import datetime
from calculations.base import PumpData


def _val(v):
    if isinstance(v, float):
        if v == int(v):
            return str(int(v))
        return f"{v:.4f}"
    if isinstance(v, bool):
        return "Да" if v else "Нет"
    return str(v)


def build_context(data: PumpData, results: dict) -> str:
    buf = io.StringIO()
    buf.write("## Данные насоса\n\n")

    spec = data.spec
    buf.write("### Характеристики\n")
    buf.write(f"- Тип: {spec.pump_type.value}\n")
    buf.write(f"- Марка: {spec.brand or '—'}\n")
    buf.write(f"- Производитель: {spec.manufacturer or '—'}\n")
    buf.write(f"- Расход Q: {_val(spec.nominal_flow)} м³/ч\n")
    buf.write(f"- Напор H: {_val(spec.nominal_head)} м\n")
    buf.write(f"- Мощность N: {_val(spec.nominal_power)} кВт\n")
    buf.write(f"- КПД: {_val(spec.efficiency)}\n\n")

    cond = data.conditions
    buf.write("### Условия эксплуатации\n")
    buf.write(f"- Среда: {cond.medium}\n")
    buf.write(f"- Температура: {_val(cond.temperature)} °C\n")
    buf.write(f"- Режим: {cond.work_mode.value}\n")
    buf.write(f"- Часов/сутки: {_val(cond.work_hours_per_day)}\n\n")

    req = data.requirements
    buf.write("### Требования\n")
    buf.write(f"- Требуемая P(t): {_val(req.required_probability)}\n")
    buf.write(f"- Требуемый K_г: {_val(req.required_readiness)}\n")
    buf.write(f"- Интервал анализа: {_val(req.analysis_interval)} ч\n\n")

    buf.write("### Узлы и детали\n")
    buf.write("| Узел | P(t) | MTBF (ч) | MTTR (ч) | λ (1/ч) | Резерв |\n")
    buf.write("|------|------|----------|----------|---------|--------|\n")
    for u in data.units:
        reserve = f"{u.reserve_count}+1" if u.has_reserve else "—"
        buf.write(f"| {u.name} | {u.reliability} | {u.mtbf:.0f} | {u.mttr:.1f} | {u.failure_rate:.6f} | {reserve} |\n")
    buf.write("\n")

    if data.failure_stats.failure_times:
        buf.write(f"### Статистика отказов\n")
        buf.write(f"- Всего насосов: {data.failure_stats.total_units}\n")
        buf.write(f"- Отказов: {data.failure_stats.total_failures}\n")
        buf.write(f"- Суммарная наработка: {_val(data.failure_stats.total_operating_hours)} ч\n")
        buf.write(f"- Массив наработок: {data.failure_stats.failure_times}\n\n")

    if not results:
        buf.write("\nРезультаты расчёта отсутствуют.\n")
        return buf.getvalue()

    buf.write("## Результаты расчётов\n\n")

    if "probabilistic" in results:
        pr = results["probabilistic"]
        buf.write("### Вероятностный метод\n")
        buf.write(f"- λ системы: {pr['lambda_system']:.6f} 1/ч\n")
        buf.write(f"- MTBF: {pr['mtbf_system']:.1f} ч\n")
        buf.write(f"- P(t): {pr['p_t_system']:.6f}\n")
        buf.write(f"- K_г: {pr['readiness_system']:.4f}\n")
        buf.write(f"- P(t) ≥ требование: {'Да' if pr['meets_requirements']['probability'] else 'НЕТ'}\n")
        buf.write(f"- K_г ≥ требование: {'Да' if pr['meets_requirements']['readiness'] else 'НЕТ'}\n")
        buf.write("По узлам:\n")
        for ur in pr.get("unit_results", []):
            buf.write(f"  - {ur['name']}: λ={ur['lambda']:.6f}, MTBF={ur['mtbf']:.1f}, P(t)={ur['p_t']:.4f}\n")
        buf.write("\n")

    if "block_diagram" in results:
        bd = results["block_diagram"]
        buf.write("### Блок-схемы надёжности\n")
        buf.write(f"- P системы: {bd['system_reliability']:.6f}\n")
        buf.write(f"- Схема: {bd['connection']}\n\n")

    if "weibull" in results:
        wb = results["weibull"]
        if wb.get("has_data"):
            buf.write("### Анализ Вейбулла\n")
            buf.write(f"- α: {wb['alpha']:.2f} ч\n")
            buf.write(f"- β: {wb['beta']:.4f}\n")
            buf.write(f"- MTBF: {wb['mtbf']:.1f} ч\n")
            buf.write(f"- P(t): {wb['p_t']:.6f}\n")
            buf.write(f"- Режим: {wb['regime']}\n\n")

    if "redundancy" in results:
        rd = results["redundancy"]
        buf.write("### Резервирование\n")
        for ur in rd.get("unit_results", []):
            buf.write(f"- {ur['name']}: одиночный={ur['p_single']:.4f}, "
                      f"горячий 2+1={ur['p_hot_2']:.4f} (+{ur['improvement_hot_2_pct']:.0f}%), "
                      f"холодный 2+1={ur['p_cold_2']:.4f} (+{ur['improvement_cold_2_pct']:.0f}%)\n")
        buf.write("\n")

    if "readiness" in results:
        ra = results["readiness"]
        buf.write("### Коэффициент готовности\n")
        buf.write(f"- K_г системы: {ra['system_readiness']:.4f}\n")
        buf.write(f"- Суммарный простой: {ra['total_downtime']:.1f} ч\n")
        buf.write(f"- K_г ≥ требование: {'Да' if ra['meets_requirements'] else 'НЕТ'}\n")
        buf.write("По узлам:\n")
        for ur in ra.get("unit_results", []):
            buf.write(f"  - {ur['name']}: K_г={ur['k_g']:.4f}, MTBF={ur['mtbf']:.1f}, MTTR={ur['mttr']:.1f}\n")
        buf.write("\n")

    if "expert" in results:
        ex = results["expert"]
        buf.write("### Экспертные оценки\n")
        buf.write(f"- P системы (средняя): {ex['system_p']:.4f}\n")
        for ur in ex.get("unit_results", []):
            buf.write(f"  - {ur['name']}: балл={ur['total_score']}/{ur['max_score']}, P={ur['p_reliability']:.4f}\n")
        buf.write("\n")

    return buf.getvalue()


def build_context_json(data: PumpData, results: dict) -> str:
    def _dataclass_to_dict(obj):
        if hasattr(obj, "__dataclass_fields__"):
            d = {}
            for field_name in obj.__dataclass_fields__:
                val = getattr(obj, field_name)
                if hasattr(val, "__dataclass_fields__"):
                    d[field_name] = _dataclass_to_dict(val)
                elif isinstance(val, list):
                    d[field_name] = [_dataclass_to_dict(v) if hasattr(v, "__dataclass_fields__") else v for v in val]
                elif isinstance(val, tuple):
                    d[field_name] = list(val)
                elif hasattr(val, "value"):
                    d[field_name] = val.value
                else:
                    d[field_name] = val
            return d
        return str(obj)

    ctx = {
        "pump_data": _dataclass_to_dict(data) if hasattr(data, "__dataclass_fields__") else str(data),
        "results": results,
        "generated_at": datetime.now().isoformat(),
    }
    return json.dumps(ctx, ensure_ascii=False, default=str, indent=2)


def detect_mode(query: str) -> str:
    q = query.lower()
    if any(w in q for w in ["анализ", "проанализируй", "что показыва", "результат", "как дела"]):
        return "analysis"
    if any(w in q for w in ["рекомендац", "улучш", "что делать", "как повыс", "совет"]):
        return "recommend"
    if any(w in q for w in ["что такое", "объясни", "определение", "что значит", "термин"]):
        return "explain"
    return "free"
