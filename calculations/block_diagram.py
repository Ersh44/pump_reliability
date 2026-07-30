import math
import numpy as np
from .base import PumpData, ConnectionType


def calc_series_reliability(reliabilities: list, t: float) -> float:
    """Последовательная схема: P_сист = Π P_i."""
    result = 1.0
    for p in reliabilities:
        result *= p
    return result


def calc_parallel_reliability(reliabilities: list, t: float) -> float:
    """Параллельная схема (резервы): P_сист = 1 - Π(1 - P_i)."""
    result = 1.0
    for p in reliabilities:
        result *= (1.0 - p)
    return 1.0 - result


def calc_k_out_of_n_reliability(p: float, k: int, n: int) -> float:
    """Схема k из n: нужно минимум k работоспособных из n."""
    result = 0.0
    for i in range(k, n + 1):
        coeff = math.comb(n, i)
        result += coeff * (p ** i) * ((1 - p) ** (n - i))
    return result


def build_block_diagram(data: PumpData, t: float) -> dict:
    """Построение блок-схемы и расчёт надёжности системы."""
    units = data.units
    if not units:
        return {"system_reliability": 1.0, "blocks": [], "connection": "N/A"}

    block_reliabilities = []
    blocks_info = []

    for u in units:
        if u.failure_rate > 0:
            p = math.exp(-u.failure_rate * t)
        elif u.mtbf > 0:
            p = math.exp(-t / u.mtbf)
        elif u.reliability > 0:
            p = u.reliability
        else:
            p = 1.0

        if u.has_reserve and u.reserve_count > 0:
            total = 1 + u.reserve_count
            p_block = calc_k_out_of_n_reliability(p, 1, total)
            block_reliabilities.append(p_block)
            blocks_info.append({
                "name": u.name,
                "p_base": p,
                "reserve": u.reserve_count,
                "total": total,
                "p_effective": p_block,
                "type": f"Резерв {u.reserve_count}+1",
            })
        else:
            block_reliabilities.append(p)
            blocks_info.append({
                "name": u.name,
                "p_base": p,
                "reserve": 0,
                "total": 1,
                "p_effective": p,
                "type": "Одиночный",
            })

    if data.connection_type == ConnectionType.SERIES:
        p_system = calc_series_reliability(block_reliabilities, t)
        conn = "Последовательная"
    elif data.connection_type == ConnectionType.PARALLEL:
        p_system = calc_parallel_reliability(block_reliabilities, t)
        conn = "Параллельная"
    else:
        p_system = calc_series_reliability(block_reliabilities, t)
        conn = "Смешанная (принято последовательная)"

    return {
        "system_reliability": p_system,
        "blocks": blocks_info,
        "connection": conn,
        "interval": t,
    }


def calc_system_reliability_curve(data: PumpData, t_max: float, n_points: int = 200) -> tuple:
    """Кривая P_сист(t)."""
    t_arr = np.linspace(0, t_max, n_points)
    p_arr = []
    for t_val in t_arr:
        result = build_block_diagram(data, t_val)
        p_arr.append(result["system_reliability"])
    return t_arr, np.array(p_arr)
