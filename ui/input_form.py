import streamlit as st
from calculations.base import (
    PumpData, PumpSpec, WorkConditions, ReliabilityRequirements,
    UnitData, FailureStatistics, RepairData,
    PumpType, WorkMode, ConnectionType, ReliabilityDistribution,
)


def render_pump_spec(data: PumpData):
    st.subheader("Характеристики насоса")
    c1, c2 = st.columns(2)
    with c1:
        data.spec.pump_type = PumpType(st.selectbox(
            "Тип насоса",
            [t.value for t in PumpType],
            index=0,
        ))
        data.spec.brand = st.text_input("Марка / модель", "")
        data.spec.manufacturer = st.text_input("Завод-изготовитель", "")
        data.spec.nominal_flow = st.number_input("Номинальный расход Q (м³/ч)", 0.0, 100000.0, 50.0, 1.0)
        data.spec.nominal_head = st.number_input("Номинальный напор H (м)", 0.0, 10000.0, 30.0, 1.0)
    with c2:
        data.spec.nominal_pressure = st.number_input("Номинальное давление P (МПа)", 0.0, 100.0, 0.6, 0.1)
        data.spec.nominal_power = st.number_input("Мощность привода N (кВт)", 0.0, 10000.0, 15.0, 0.1)
        data.spec.nominal_rpm = st.number_input("Число оборотов n (об/мин)", 0.0, 100000.0, 2900.0, 10.0)
        data.spec.efficiency = st.number_input("КПД", 0.0, 1.0, 0.72, 0.01)
        data.spec.mass = st.number_input("Масса (кг)", 0.0, 100000.0, 120.0, 1.0)


def render_conditions(data: PumpData):
    st.subheader("Условия эксплуатации")
    c1, c2 = st.columns(2)
    with c1:
        data.conditions.medium = st.text_input("Среда перекачки", "Вода")
        data.conditions.temperature = st.number_input("Температура среды (°C)", -50.0, 500.0, 20.0, 1.0)
        data.conditions.pressure_in = st.number_input("Давление на входе (МПа)", 0.0, 100.0, 0.1, 0.01)
        data.conditions.pressure_out = st.number_input("Давление на выходе (МПа)", 0.0, 100.0, 0.6, 0.01)
        data.conditions.viscosity = st.number_input("Вязкость (мПа·с)", 0.1, 10000.0, 1.0, 0.1)
    with c2:
        data.conditions.density = st.number_input("Плотность (кг/м³)", 100.0, 5000.0, 1000.0, 1.0)
        data.conditions.solid_content = st.number_input("Содержание твёрдых частиц (%)", 0.0, 100.0, 0.0, 0.1)
        data.conditions.work_hours_per_day = st.number_input("Часов работы в сутки", 1.0, 24.0, 24.0, 1.0)
        data.conditions.start_per_day = int(st.number_input("Запусков в сутки", 1.0, 1000.0, 1.0, 1.0))
        data.conditions.work_mode = WorkMode(st.selectbox(
            "Режим работы",
            [m.value for m in WorkMode],
            index=0,
        ))


def render_requirements(data: PumpData):
    st.subheader("Требования к надёжности")
    c1, c2 = st.columns(2)
    with c1:
        data.requirements.required_probability = st.slider(
            "Требуемая P(t)", 0.0, 1.0, 0.95, 0.01)
        data.requirements.required_readiness = st.slider(
            "Требуемый K_г", 0.0, 1.0, 0.95, 0.01)
    with c2:
        data.requirements.analysis_interval = st.number_input(
            "Интервал анализа (ч)", 1.0, 1000000.0, 8760.0, 100.0)
        data.requirements.max_downtime_cost = st.number_input(
            "Потери от простоя (руб/ч)", 0.0, 10000000.0, 0.0, 100.0)


def render_units(data: PumpData):
    st.subheader("Узлы и детали насоса")

    if "units" not in st.session_state:
        st.session_state.units = [
            UnitData(name="Рабочее колесо", reliability=0.98, mtbf=15000.0, mttr=8.0),
            UnitData(name="Подшипники", reliability=0.95, mtbf=8000.0, mttr=4.0),
            UnitData(name="Уплотнения", reliability=0.93, mtbf=6000.0, mttr=2.0),
            UnitData(name="Вал", reliability=0.99, mtbf=25000.0, mttr=12.0),
            UnitData(name="Корпус", reliability=0.995, mtbf=50000.0, mttr=24.0),
            UnitData(name="Электродвигатель", reliability=0.97, mtbf=12000.0, mttr=16.0),
        ]

    units = st.session_state.units

    cols = st.columns([3, 1, 1, 1, 1, 1, 1, 1])
    headers = ["Узел", "P(t)", "MTBF (ч)", "MTTR (ч)", "λ (1/ч)", "Резерв", "Кол-во", "Удалить"]
    for col, header in zip(cols, headers):
        col.markdown(f"**{header}**")

    indices_to_remove = []
    for i, unit in enumerate(units):
        cols = st.columns([3, 1, 1, 1, 1, 1, 1, 1])
        unit.name = cols[0].text_input(f"name_{i}", unit.name, key=f"uname_{i}")
        unit.reliability = cols[1].number_input(f"rel_{i}", 0.0, 1.0, float(unit.reliability), 0.01, key=f"urel_{i}", format="%.4f")
        unit.mtbf = cols[2].number_input(f"mtbf_{i}", 0.0, 10000000.0, float(unit.mtbf), 100.0, key=f"umtbf_{i}")
        unit.mttr = cols[3].number_input(f"mttr_{i}", 0.0, 10000.0, float(unit.mttr), 0.5, key=f"umttr_{i}")
        unit.failure_rate = cols[4].number_input(f"lam_{i}", 0.0, 1.0, float(unit.failure_rate), 0.00001, key=f"ulam_{i}", format="%.6f")
        unit.has_reserve = cols[5].checkbox("Да", unit.has_reserve, key=f"ures_{i}")
        unit.reserve_count = int(cols[6].number_input(f"rcnt_{i}", 0.0, 10.0, float(unit.reserve_count), 1.0, key=f"rcnt_{i}"))
        if cols[7].button("✕", key=f"urem_{i}"):
            indices_to_remove.append(i)

    for idx in reversed(indices_to_remove):
        units.pop(idx)

    if st.button("＋ Добавить узел"):
        units.append(UnitData(name=f"Новый узел {len(units)+1}", reliability=0.99, mtbf=10000.0, mttr=4.0))

    data.units = units

    st.subheader("Схема соединения")
    data.connection_type = ConnectionType(st.selectbox(
        "Тип соединения",
        [c.value for c in ConnectionType],
        index=0,
        key="conn_type",
    ))


def render_failure_stats(data: PumpData):
    st.subheader("Статистика отказов")
    c1, c2 = st.columns(2)
    with c1:
        data.failure_stats.total_units = int(st.number_input(
            "Количество насосов в эксплуатации", 1.0, 10000.0, 1.0, 1.0))
        data.failure_stats.total_failures = int(st.number_input(
            "Общее количество отказов", 0.0, 100000.0, 0.0, 1.0))
        data.failure_stats.total_operating_hours = st.number_input(
            "Суммарная наработка парка (ч)", 0.0, 100000000.0, 50000.0, 1000.0)
    with c2:
        raw = st.text_area(
            "Наработки до отказа (ч, через запятую)",
            placeholder="1200, 3400, 5600, 7800, ...",
            height=100,
        )
        if raw.strip():
            try:
                data.failure_stats.failure_times = [float(x.strip()) for x in raw.split(",") if x.strip()]
            except ValueError:
                st.error("Ошибка: введите числа через запятую")
        data.failure_stats.distribution = ReliabilityDistribution(st.selectbox(
            "Закон распределения",
            [d.value for d in ReliabilityDistribution],
            index=0,
        ))


def render_repair(data: PumpData):
    st.subheader("Параметры восстановления")
    c1, c2 = st.columns(2)
    with c1:
        data.repair.mttr = st.number_input(
            "Среднее время восстановления MTTR (ч)", 0.1, 1000.0, 4.0, 0.5)
        data.repair.spare_parts_available = st.checkbox(
            "Запасные части на складе", data.repair.spare_parts_available)
    with c2:
        data.repair.personnel_qualification = st.selectbox(
            "Квалификация персонала",
            ["Низкая", "Средняя", "Высокая"],
            index=1,
        )
        data.repair.diagnostics_available = st.checkbox(
            "Средства диагностики", data.repair.diagnostics_available)


def render_expert_form() -> dict:
    st.subheader("Экспертные оценки (1-5)")
    from calculations.expert import EXPERT_CRITERIA

    scores = {}
    cols = st.columns(2)
    for i, (key, criteria) in enumerate(EXPERT_CRITERIA.items()):
        col = cols[i % 2]
        scores[key] = col.slider(
            criteria["name"], 1, 5, 3, key=f"expert_{key}")
    return scores


def render_all_input(data: PumpData):
    render_pump_spec(data)
    st.divider()
    render_conditions(data)
    st.divider()
    render_requirements(data)
    st.divider()
    render_units(data)
    st.divider()
    render_failure_stats(data)
    st.divider()
    render_repair(data)
