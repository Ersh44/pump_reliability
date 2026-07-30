import math
import numpy as np
from scipy import stats
from .base import PumpData


def weibull_reliability(t: float, alpha: float, beta: float) -> float:
    """P(t) = e^(-(t/α)^β) — распределение Вейбулла."""
    if t <= 0 or alpha <= 0:
        return 1.0
    return math.exp(-((t / alpha) ** beta))


def weibull_hazard(t: float, alpha: float, beta: float) -> float:
    """λ(t) = (β/α) * (t/α)^(β-1) — интенсивность отказов Вейбулла."""
    if t <= 0 or alpha <= 0:
        return 0.0 if beta > 1 else (beta / alpha)
    return (beta / alpha) * ((t / alpha) ** (beta - 1))


def weibull_mean_life(alpha: float, beta: float) -> float:
    """Средний срок службы: MTBF = α * Γ(1 + 1/β)."""
    if alpha <= 0 or beta <= 0:
        return 0.0
    return alpha * math.gamma(1.0 + 1.0 / beta)


def fit_weibull(failure_times: list) -> tuple:
    """Подгонка параметров Вейбулла по массиву наработок до отказа."""
    if len(failure_times) < 2:
        return 0.0, 0.0
    data = np.array(failure_times, dtype=float)
    data = data[data > 0]
    if len(data) < 2:
        return 0.0, 0.0
    shape, loc, scale = stats.weibull_min.fit(data, floc=0)
    return scale, shape


def fit_normal(failure_times: list) -> tuple:
    """Подгонка нормального распределения: (μ, σ)."""
    if len(failure_times) < 2:
        return 0.0, 0.0
    data = np.array(failure_times, dtype=float)
    mu = np.mean(data)
    sigma = np.std(data, ddof=1)
    return mu, sigma


def fit_lognormal(failure_times: list) -> tuple:
    """Подгонка логнормального распределения: (μ_ln, σ_ln)."""
    if len(failure_times) < 2:
        return 0.0, 0.0
    data = np.array(failure_times, dtype=float)
    data = data[data > 0]
    if len(data) < 2:
        return 0.0, 0.0
    log_data = np.log(data)
    mu_ln = np.mean(log_data)
    sigma_ln = np.std(log_data, ddof=1)
    return mu_ln, sigma_ln


def run_weibull_analysis(data: PumpData) -> dict:
    """Анализ распределения Вейбулла."""
    fs = data.failure_stats
    failure_times = fs.failure_times
    t = data.requirements.analysis_interval

    result = {
        "has_data": len(failure_times) >= 2,
        "data_points": len(failure_times),
        "alpha": 0.0,
        "beta": 0.0,
        "mtbf": 0.0,
        "p_t": 0.0,
        "t_array": np.array([]),
        "p_array": np.array([]),
        "hazard_array": np.array([]),
        "regime": "",
        "fit_params": {},
    }

    if not result["has_data"]:
        return result

    alpha, beta = fit_weibull(failure_times)
    mtbf = weibull_mean_life(alpha, beta)
    p_t = weibull_reliability(t, alpha, beta)

    t_arr = np.linspace(0, max(t * 1.2, alpha * 3), 200)
    p_arr = np.array([weibull_reliability(tv, alpha, beta) for tv in t_arr])
    h_arr = np.array([weibull_hazard(tv, alpha, beta) for tv in t_arr])

    if beta < 1:
        regime = "Снижающаяся интенсивность (приработка)"
    elif beta == 1:
        regime = "Постоянная интенсивность (случайные отказы)"
    else:
        regime = "Растущая интенсивность (износ)"

    result.update({
        "alpha": alpha,
        "beta": beta,
        "mtbf": mtbf,
        "p_t": p_t,
        "t_array": t_arr,
        "p_array": p_arr,
        "hazard_array": h_arr,
        "regime": regime,
        "fit_params": {
            "alpha": round(alpha, 2),
            "beta": round(beta, 4),
            "mtbf": round(mtbf, 2),
        },
    })
    return result
