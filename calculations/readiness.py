import math
from .base import PumpData


def calc_readiness_coefficient(mtbf: float, mttr: float) -> float:
    """K_г = MTBF / (MTBF + MTTR)."""
    if mtbf + mttr <= 0:
        return 0.0
    return mtbf / (mtbf + mttr)


def calc_utilization_coefficient(mtbf: float, mttr: float) -> float:
    """K_т = MTBF / (MTBF + MTTR) — коэффициент технического использования."""
    return calc_readiness_coefficient(mtbf, mttr)


def calc_time_between_repairs(mtbf: float, mttr: float) -> float:
    """Среднее время наработки на восстановление: T_нв = MTBF / N_отк."""
    return mtbf


def calc_readiness_analysis(data: PumpData) -> dict:
    """Полный анализ готовности по узлам."""
    t = data.requirements.analysis_interval
    unit_results = []
    total_downtime = 0.0
    total_work_time = 0.0

    for u in data.units:
        if u.failure_rate > 0:
            lam = u.failure_rate
            mtbf = 1.0 / lam if lam > 0 else float('inf')
        elif u.mtbf > 0:
            mtbf = u.mtbf
            lam = 1.0 / mtbf
        else:
            lam = 0.0
            mtbf = float('inf')

        mttr = u.mttr if u.mttr > 0 else data.repair.mttr
        k_g = calc_readiness_coefficient(mtbf, mttr)

        expected_failures = lam * t if lam > 0 else 0.0
        expected_downtime = expected_failures * mttr
        available_time = t - expected_downtime

        total_downtime += expected_downtime
        total_work_time += available_time

        unit_results.append({
            "name": u.name,
            "lambda": lam,
            "mtbf": mtbf,
            "mttr": mttr,
            "k_g": k_g,
            "expected_failures": expected_failures,
            "expected_downtime": expected_downtime,
            "available_time": available_time,
        })

    avg_k_g = total_work_time / (total_work_time + total_downtime) if (total_work_time + total_downtime) > 0 else 0.0

    return {
        "interval": t,
        "unit_results": unit_results,
        "system_readiness": avg_k_g,
        "total_downtime": total_downtime,
        "total_work_time": total_work_time,
        "meets_requirements": avg_k_g >= data.requirements.required_readiness,
    }
