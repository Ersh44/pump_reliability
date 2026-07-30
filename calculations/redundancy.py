import math
import numpy as np
from .base import PumpData


def redundancy_hot(p: float, n: int) -> float:
    """Горячее резервирование (одновременная работа n элементов).
    P = 1 - (1-p)^n — нужен хотя бы один из n.
    """
    return 1.0 - (1.0 - p) ** n


def redundancy_cold(p: float, mttr: float, n: int, t: float) -> float:
    """Холодное резервирование (с переключением).
    Приближение для n=2: P ≈ p1 * (1 + λ*MTTR)
    Для общего случая используется суммарная формула.
    """
    if n <= 1:
        return p
    if p >= 1.0:
        return 1.0
    lam = -math.log(p) / t if p > 0 and t > 0 else 0.0
    if lam <= 0:
        return 1.0

    total = 0.0
    for i in range(n):
        term = math.comb(n, i) * ((-1) ** i) * math.exp(-i * lam * t)
        total += term
    p_system = 1.0 - (1.0 - total) * (1.0 + n * lam * mttr)
    return max(0.0, min(1.0, p_system))


def redundancy_standby(p: float, switch_reliability: float, n: int) -> float:
    """Резервирование с коэффициентом переключения."""
    return 1.0 - (1.0 - p * switch_reliability) ** n


def calc_redundancy_analysis(data: PumpData) -> dict:
    """Анализ влияния резервирования на надёжность."""
    t = data.requirements.analysis_interval
    results = []

    for u in data.units:
        if u.failure_rate > 0:
            p = math.exp(-u.failure_rate * t)
        elif u.mtbf > 0:
            p = math.exp(-t / u.mtbf)
        else:
            p = u.reliability if u.reliability > 0 else 0.99

        p_hot_1 = redundancy_hot(p, 1)
        p_hot_2 = redundancy_hot(p, 2)
        p_hot_3 = redundancy_hot(p, 3)
        p_cold_2 = redundancy_cold(p, u.mttr, 2, t)

        lam = -math.log(p) / t if p > 0 and t > 0 else 0.0
        mtbf_1 = 1.0 / lam if lam > 0 else float('inf')
        mtbf_hot_2 = mtbf_1 * 1.5 if lam > 0 else float('inf')
        mtbf_hot_3 = mtbf_1 * (11.0 / 6.0) if lam > 0 else float('inf')

        improvement_hot_2 = ((p_hot_2 - p) / p * 100) if p > 0 else 0.0
        improvement_cold_2 = ((p_cold_2 - p) / p * 100) if p > 0 else 0.0

        results.append({
            "name": u.name,
            "p_single": p,
            "p_hot_2": p_hot_2,
            "p_hot_3": p_hot_3,
            "p_cold_2": p_cold_2,
            "mtbf_single": mtbf_1,
            "mtbf_hot_2": mtbf_hot_2,
            "mtbf_hot_3": mtbf_hot_3,
            "improvement_hot_2_pct": improvement_hot_2,
            "improvement_cold_2_pct": improvement_cold_2,
        })

    return {
        "interval": t,
        "unit_results": results,
    }


def calc_reserve_curve(p: float, t_max: float, n_points: int = 100) -> dict:
    """Кривые P(t) для различного числа резервов."""
    t_arr = np.linspace(0, t_max, n_points)
    lam = -math.log(p) / t_max if p > 0 and t_max > 0 else 0.0
    curves = {}
    for n_reserves in [0, 1, 2, 3]:
        n_total = 1 + n_reserves
        if n_reserves == 0:
            curves[f"{n_reserves}+1"] = np.exp(-lam * t_arr)
        else:
            p_arr = np.zeros_like(t_arr)
            for i, tv in enumerate(t_arr):
                p_base = math.exp(-lam * tv) if lam > 0 else 1.0
                p_arr[i] = redundancy_hot(p_base, n_total)
            curves[f"{n_reserves}+1"] = p_arr
    return {"t_array": t_arr, "curves": curves}
