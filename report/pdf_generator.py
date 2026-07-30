import io
import os
from datetime import datetime
from reportlab.lib.pagesizes import A4
from reportlab.lib import colors
from reportlab.lib.units import mm
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, Image
)
from reportlab.lib.enums import TA_LEFT, TA_CENTER
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from calculations.base import PumpData

pdfmetrics.registerFont(TTFont("DejaVuSans", "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"))
pdfmetrics.registerFont(TTFont("DejaVuSans-Bold", "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"))


def _make_styles():
    styles = getSampleStyleSheet()
    styles.add(ParagraphStyle(
        "TitleRu", parent=styles["Title"], fontName="DejaVuSans-Bold",
        fontSize=16, spaceAfter=12,
    ))
    styles.add(ParagraphStyle(
        "HeadingRu", parent=styles["Heading2"], fontName="DejaVuSans-Bold",
        fontSize=13, spaceAfter=8, spaceBefore=12,
    ))
    styles.add(ParagraphStyle(
        "BodyRu", parent=styles["BodyText"], fontName="DejaVuSans",
        fontSize=10, leading=14,
    ))
    return styles


def _data_to_table(rows: list, col_widths=None) -> Table:
    t = Table(rows, colWidths=col_widths)
    t.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#4472C4")),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("FONTNAME", (0, 0), (-1, -1), "DejaVuSans"),
        ("FONTSIZE", (0, 0), (-1, 0), 9),
        ("FONTSIZE", (0, 1), (-1, -1), 8),
        ("ALIGN", (0, 0), (-1, -1), "CENTER"),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#D6E4F0")]),
        ("TOPPADDING", (0, 0), (-1, -1), 4),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
    ]))
    return t


def generate_pdf(
    data: PumpData,
    results: dict,
    figures: dict = None,
) -> bytes:
    """Генерация PDF-отчёта. Возвращает bytes."""
    buf = io.BytesIO()
    doc = SimpleDocTemplate(buf, pagesize=A4,
                            leftMargin=20*mm, rightMargin=20*mm,
                            topMargin=20*mm, bottomMargin=20*mm)
    styles = _make_styles()
    story = []

    story.append(Paragraph("Отчёт по расчёту отказоустойчивости насоса", styles["TitleRu"]))
    story.append(Paragraph(
        f"Дата: {datetime.now().strftime('%d.%m.%Y %H:%M')}",
        styles["BodyRu"]))
    story.append(Spacer(1, 12))

    # 1. Характеристики насоса
    story.append(Paragraph("1. Характеристики насоса", styles["HeadingRu"]))
    spec = data.spec
    spec_rows = [
        ["Параметр", "Значение"],
        ["Тип насоса", spec.pump_type.value],
        ["Марка", spec.brand or "—"],
        ["Завод-изготовитель", spec.manufacturer or "—"],
        ["Расход Q (м³/ч)", f"{spec.nominal_flow}"],
        ["Напор H (м)", f"{spec.nominal_head}"],
        ["Давление P (МПа)", f"{spec.nominal_pressure}"],
        ["Мощность N (кВт)", f"{spec.nominal_power}"],
        ["Обороты n (об/мин)", f"{spec.nominal_rpm}"],
        ["КПД", f"{spec.efficiency}"],
        ["Масса (кг)", f"{spec.mass}"],
    ]
    story.append(_data_to_table(spec_rows, col_widths=[80*mm, 80*mm]))
    story.append(Spacer(1, 8))

    # 2. Условия эксплуатации
    story.append(Paragraph("2. Условия эксплуатации", styles["HeadingRu"]))
    cond = data.conditions
    cond_rows = [
        ["Параметр", "Значение"],
        ["Среда", cond.medium],
        ["Температура (°C)", f"{cond.temperature}"],
        ["Давление вход/выход (МПа)", f"{cond.pressure_in} / {cond.pressure_out}"],
        ["Вязкость (мПа·с)", f"{cond.viscosity}"],
        ["Плотность (кг/м³)", f"{cond.density}"],
        ["Режим работы", cond.work_mode.value],
        ["Часов в сутки", f"{cond.work_hours_per_day}"],
    ]
    story.append(_data_to_table(cond_rows, col_widths=[80*mm, 80*mm]))
    story.append(Spacer(1, 8))

    # 3. Узлы насоса
    story.append(Paragraph("3. Узлы и детали", styles["HeadingRu"]))
    if data.units:
        unit_rows = [["Узел", "P(t)", "MTBF (ч)", "MTTR (ч)", "λ (1/ч)", "Резерв"]]
        for u in data.units:
            unit_rows.append([
                u.name,
                f"{u.reliability:.4f}",
                f"{u.mtbf:.0f}",
                f"{u.mttr:.1f}",
                f"{u.failure_rate:.6f}",
                f"{u.reserve_count}" if u.has_reserve else "—",
            ])
        story.append(_data_to_table(unit_rows, col_widths=[35*mm, 20*mm, 25*mm, 20*mm, 30*mm, 20*mm]))
    else:
        story.append(Paragraph("Узлы не заданы", styles["BodyRu"]))
    story.append(Spacer(1, 8))

    # 4. Результаты расчётов
    story.append(Paragraph("4. Результаты расчётов", styles["HeadingRu"]))

    if "probabilistic" in results:
        pr = results["probabilistic"]
        story.append(Paragraph("4.1 Вероятностный метод", styles["BodyRu"]))
        pr_rows = [
            ["Параметр", "Значение"],
            ["λ системы (1/ч)", f"{pr['lambda_system']:.6f}"],
            ["MTBF (ч)", f"{pr['mtbf_system']:.1f}"],
            ["P(t)", f"{pr['p_t_system']:.6f}"],
            ["K_г", f"{pr['readiness_system']:.4f}"],
            ["Интервал (ч)", f"{pr['interval']:.0f}"],
        ]
        story.append(_data_to_table(pr_rows, col_widths=[80*mm, 80*mm]))
        story.append(Spacer(1, 6))

        met_prob = "ДА" if pr["meets_requirements"]["probability"] else "НЕТ"
        met_read = "ДА" if pr["meets_requirements"]["readiness"] else "НЕТ"
        story.append(Paragraph(f"P(t) соответствует требованиям: {met_prob}", styles["BodyRu"]))
        story.append(Paragraph(f"K_г соответствует требованиям: {met_read}", styles["BodyRu"]))
        story.append(Spacer(1, 8))

    if "block_diagram" in results:
        bd = results["block_diagram"]
        story.append(Paragraph("4.2 Метод блок-схем", styles["BodyRu"]))
        story.append(Paragraph(f"P_сист = {bd['system_reliability']:.6f}", styles["BodyRu"]))
        story.append(Paragraph(f"Схема: {bd['connection']}", styles["BodyRu"]))
        story.append(Spacer(1, 8))

    if "weibull" in results:
        wb = results["weibull"]
        if wb.get("has_data"):
            story.append(Paragraph("4.3 Анализ Вейбулла", styles["BodyRu"]))
            wb_rows = [
                ["Параметр", "Значение"],
                ["α", f"{wb['alpha']:.2f}"],
                ["β", f"{wb['beta']:.4f}"],
                ["MTBF", f"{wb['mtbf']:.1f}"],
                ["P(t)", f"{wb['p_t']:.6f}"],
                ["Режим", wb["regime"]],
            ]
            story.append(_data_to_table(wb_rows, col_widths=[80*mm, 80*mm]))
            story.append(Spacer(1, 8))

    if "redundancy" in results:
        rd = results["redundancy"]
        story.append(Paragraph("4.4 Анализ резервирования", styles["BodyRu"]))
        for ur in rd.get("unit_results", []):
            story.append(Paragraph(
                f"{ur['name']}: одиночный={ur['p_single']:.4f}, "
                f"горячий 2+1={ur['p_hot_2']:.4f}, холодный 2+1={ur['p_cold_2']:.4f}",
                styles["BodyRu"]))
        story.append(Spacer(1, 8))

    if "readiness" in results:
        ra = results["readiness"]
        story.append(Paragraph("4.5 Коэффициент готовности", styles["BodyRu"]))
        story.append(Paragraph(f"K_г (системы) = {ra['system_readiness']:.4f}", styles["BodyRu"]))
        story.append(Paragraph(f"Суммарный простой: {ra['total_downtime']:.1f} ч", styles["BodyRu"]))
        story.append(Spacer(1, 8))

    if "expert" in results:
        ex = results["expert"]
        story.append(Paragraph("4.6 Метод экспертных оценок", styles["BodyRu"]))
        story.append(Paragraph(f"P (средняя) = {ex['system_p']:.4f}", styles["BodyRu"]))
        story.append(Spacer(1, 8))

    # 5. Выводы и рекомендации
    story.append(Paragraph("5. Выводы и рекомендации", styles["HeadingRu"]))

    recommendations = []
    if "probabilistic" in results:
        pr = results["probabilistic"]
        if not pr["meets_requirements"]["probability"]:
            recommendations.append(
                "— Вероятность безотказной работы не соответствует требованиям. "
                "Рассмотрите резервирование или замену критических узлов.")
        if not pr["meets_requirements"]["readiness"]:
            recommendations.append(
                "— Коэффициент готовности ниже требуемого. "
                "Рекомендуется сократить время восстановления (MTTR).")

    if "weibull" in results:
        wb = results["weibull"]
        if wb.get("has_data") and wb["beta"] > 1:
            recommendations.append(
                "— Обнаружен режим износа (β > 1). "
                "Рекомендуется плановая замена с интервалом, "
                "определяемым кривой P(t).")

    if "redundancy" in results:
        rd = results["redundancy"]
        for ur in rd.get("unit_results", []):
            if ur["improvement_hot_2_pct"] > 50:
                recommendations.append(
                    f"— Узел «{ur['name']}»значительно выигрывает от резервирования "
                    f"(+{ur['improvement_hot_2_pct']:.0f}%). Рекомендуется добавить резерв.")

    if not recommendations:
        recommendations.append("— Все требования выполнены. Дополнительных рекомендаций нет.")

    for rec in recommendations:
        story.append(Paragraph(rec, styles["BodyRu"]))

    doc.build(story)
    return buf.getvalue()
