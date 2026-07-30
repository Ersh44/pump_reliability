import math
import numpy as np
from .base import PumpData, ReliabilityDistribution


def calc_exponential_reliability(lam: float, t: float) -> float:
    """P(t) = e^(-λt) — экспоненциальное распределение."""
    return math.exp(-lam * t)


def calc_exponential_mtbf(lam: float) -> float:
    """MTBF = 1/λ."""
    if lam <= 0:
        return float('inf')
    return 1.0 / lam


def calc_failure_rate_from_stats(data: PumpData) -> float:
    """λ = количество_отказов / суммарная_наработка."""
    fs = data.failure_stats
    if fs.total_operating_hours <= 0:
        if fs.total_failures > 0 and fs.total_units > 0:
            return fs.total_failures / (fs.total_units * data.requirements.analysis_interval)
        return 0.0
    return fs.total_failures / fs.total_operating_hours


def calc_reliability_from_mtbf(mtbf: float, t: float) -> float:
    """P(t) = e^(-t/MTBF)."""
    if mtbf <= 0:
        return 0.0
    return math.exp(-t / mtbf)


def calc_readiness(mtbf: float, mttr: float) -> float:
    """K_г = MTBF / (MTBF + MTTR)."""
    if mtbf + mttr <= 0:
        return 0.0
    return mtbf / (mtbf + mttr)


def calc_reliability_array(lam: float, t_max: float, n_points: int = 200) -> tuple:
    """Возвращает массивы (t, P(t)) для экспоненциального закона."""
    t_arr = np.linspace(0, t_max, n_points)
    p_arr = np.exp(-lam * t_arr)
    return t_arr, p_arr


def run_probabilistic(data: PumpData) -> dict:
    """Основной расчёт вероятностным методом."""
    lam = calc_failure_rate_from_stats(data)
    t = data.requirements.analysis_interval
    mtbf = calc_exponential_mtbf(lam)
    p_t = calc_exponential_reliability(lam, t)
    mttr = data.repair.mttr
    readiness = calc_readiness(mtbf, mttr)

    t_arr, p_arr = calc_reliability_array(lam, t)

    unit_results = []
    for u in data.units:
        if u.failure_rate > 0:
            u_lam = u.failure_rate
        elif u.mtbf > 0:
            u_lam = 1.0 / u.mtbf
        elif u.reliability > 0 and t > 0:
            u_lam = -math.log(u.reliability) / t
        else:
            u_lam = 0.0
        u_mtbf = calc_exponential_mtbf(u_lam) if u_lam > 0 else float('inf')
        u_p = calc_exponential_reliability(u_lam, t) if u_lam > 0 else 1.0
        unit_results.append({
            "name": u.name,
            "lambda": u_lam,
            "mtbf": u_mtbf,
            "p_t": u_p,
            "mttr": u.mttr,
        })

    return {
        "lambda_system": lam,
        "mtbf_system": mtbf,
        "p_t_system": p_t,
        "readiness_system": readiness,
        "mttr": mttr,
        "interval": t,
        "t_array": t_arr,
        "p_array": p_arr,
        "unit_results": unit_results,
        "meets_requirements": {
            "probability": p_t >= data.requirements.required_probability,
            "readiness": readiness >= data.requirements.required_readiness,
        },
    }
