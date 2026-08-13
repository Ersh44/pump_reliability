import numpy as np
from .base import PumpData

try:
    from reliability.Repairable_systems import MCF_nonparametric, ROCOF, optimal_replacement_time
    _HAS_RELIABILITY = True
except Exception:  # pragma: no cover
    _HAS_RELIABILITY = False


def _cumulative_mean(data):
    """Среднее кумулятивное число отказов (MCF) — простой непараметрический расчёт."""
    times = np.sort(np.asarray(data, dtype=float))
    times = times[times > 0]
    if len(times) == 0:
        return [], []
    n = np.arange(1, len(times) + 1)
    return times.tolist(), (n / len(times)).tolist()


def run_recoverable_analysis(data: PumpData) -> dict:
    """
    Анализ восстановимых систем: MCF (среднее кумулятивное число отказов)
    и ROCOF (интенсивность отказов) для оценки повторяющихся отказов насоса.
    """
    fs = data.failure_stats
    failure_times = sorted([float(x) for x in fs.failure_times if x > 0])
    has_data = len(failure_times) >= 2

    result = {
        "has_data": has_data,
        "recoverable_points": len(failure_times),
        "trend": "",
        "mcf_times": [],
        "mcf_values": [],
        "rocof_alpha": None,
        "rocof_beta": None,
        "rocof_times": [],
        "rocof_values": [],
        "optimal_replacement": None,
        "method": "",
    }

    if not has_data:
        return result

    # 1) MCF и тренд
    mcf_times, mcf_values = _cumulative_mean(failure_times)
    result["mcf_times"] = mcf_times
    result["mcf_values"] = mcf_values

    if len(mcf_values) >= 3:
        x = np.array(mcf_times, dtype=float)
        y = np.array(mcf_values, dtype=float)
        # степень выпуклости: сравнение с линейной интерполяцией
        k = np.polyfit(x, y, 2)
        if k[0] > 1e-6:
            trend = "Растущая интенсивность отказов (ухудшение) — нужна замена/модернизация узла"
        elif k[0] < -1e-6:
            trend = "Снижающаяся интенсивность (приработка/улучшение)"
        else:
            trend = "Линейный рост MCF (случайные отказы, стабильный процесс)"
        result["trend"] = trend

    # 2) ROCOF — интенсивность отказов (аппроксимация α·t^β)
    times_np = np.array(failure_times, dtype=float)
    cumulative = np.arange(1, len(times_np) + 1)
    if len(times_np) >= 3:
        try:
            # степенная модель λ(t) = α·t^β: ln(λ) = ln(α) + β·ln(t)
            log_t = np.log(times_np)
            log_cum = np.log(cumulative)
            beta, log_alpha = np.polyfit(log_t, log_cum, 1)
            alpha = np.exp(log_alpha)
            result["rocof_alpha"] = alpha
            result["rocof_beta"] = beta
            # кумулятивная интенсивность MCF(t) = α·t^(β+1)/(β+1)
            result["rocof_times"] = np.linspace(
                times_np[0], times_np[-1] * 1.1, 100).tolist()
            result["rocof_values"] = [
                alpha * (t ** (beta + 1)) / (beta + 1)
                for t in result["rocof_times"]
            ]
        except Exception:
            pass

    # 3) Оптимальный срок замены (по затратам)
    cost_pm = data.repair.mttr * 1000.0 if data.repair.mttr > 0 else 5000.0
    cost_cm = cost_pm * 5.0
    try:
        from .weibull import fit_weibull
        fit = fit_weibull(failure_times, fs.censored_times)
        if fit.get("ok"):
            alpha = fit["alpha"]
            beta = fit["beta"]
            if _HAS_RELIABILITY:
                opt = optimal_replacement_time(
                    cost_PM=cost_pm,
                    cost_CM=cost_cm,
                    weibull_alpha=alpha,
                    weibull_beta=beta,
                    show_time_plot=False,
                    show_ratio_plot=False,
                    print_results=False,
                )
                # достаём время минимума отношения затрат из атрибутов
                t_opt = None
                for attr in ("time", "optimal_time", "results"):
                    if hasattr(opt, attr):
                        v = getattr(opt, attr)
                        if isinstance(v, (int, float)):
                            t_opt = v
                            break
                if t_opt is None and hasattr(opt, "time_array"):
                    ratios = opt.cost_ratio_array if hasattr(opt, "cost_ratio_array") else None
                    if ratios is not None:
                        t_opt = opt.time_array[int(np.argmin(ratios))]
                result["optimal_replacement"] = t_opt
            else:
                # аналитическое приближение (fallback)
                t_opt = alpha * ((cost_cm / (cost_cm - cost_pm)) ** (1.0 / beta))
                result["optimal_replacement"] = float(t_opt)
            result["optimal_replacement_cost_pm"] = cost_pm
            result["optimal_replacement_cost_cm"] = cost_cm
            result["optimal_replacement_alpha"] = alpha
            result["optimal_replacement_beta"] = beta
    except Exception:
        pass

    result["method"] = "reliability (Repairable_systems) / аналитический"
    return result
