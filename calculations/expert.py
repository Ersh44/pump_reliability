import math
from .base import PumpData


EXPERT_CRITERIA = {
    "corrosion": {"name": "Коррозионная стойкость", "min": 1, "max": 5},
    "vibration": {"name": "Устойчивость к вибрации", "min": 1, "max": 5},
    "thermal": {"name": "Термостойкость", "min": 1, "max": 5},
    "wear": {"name": "Износостойкость", "min": 1, "max": 5},
    "sealing": {"name": "Надёжность уплотнений", "min": 1, "max": 5},
    "maintenance": {"name": "Простота обслуживания", "min": 1, "max": 5},
    "availability": {"name": "Доступность запчастей", "min": 1, "max": 5},
    "complexity": {"name": "Простота конструкции", "min": 1, "max": 5},
}


def expert_score_to_reliability(score: float, max_score: float) -> float:
    """Преобразование экспертной оценки в коэффициент надёжности."""
    if max_score <= 0:
        return 0.5
    normalized = score / max_score
    return 0.5 + 0.45 * normalized


def expert_reliability_to_mtbf(p: float, t: float) -> float:
    """Преобразование P в MTBF при экспоненциальном законе."""
    if p <= 0 or p >= 1:
        return float('inf')
    lam = -math.log(p) / t
    return 1.0 / lam if lam > 0 else float('inf')


def run_expert_analysis(data: PumpData, expert_scores: dict) -> dict:
    """Анализ методом экспертных оценок.

    expert_scores: dict вида {"corrosion": 4, "vibration": 3, ...}
    """
    t = data.requirements.analysis_interval
    unit_results = []

    for u in data.units:
        total_score = 0.0
        max_possible = 0.0
        criteria_details = []

        for key, criteria in EXPERT_CRITERIA.items():
            score = expert_scores.get(key, 3)
            total_score += score
            max_possible += criteria["max"]
            criteria_details.append({
                "name": criteria["name"],
                "score": score,
                "max": criteria["max"],
            })

        avg_score = total_score / len(EXPERT_CRITERIA) if EXPERT_CRITERIA else 0
        p_expert = expert_score_to_reliability(total_score, max_possible)
        mtbf_expert = expert_reliability_to_mtbf(p_expert, t)

        unit_results.append({
            "name": u.name,
            "total_score": total_score,
            "max_score": max_possible,
            "avg_score": avg_score,
            "p_reliability": p_expert,
            "mtbf": mtbf_expert,
            "criteria": criteria_details,
        })

    if unit_results:
        avg_p = sum(r["p_reliability"] for r in unit_results) / len(unit_results)
    else:
        avg_p = 0.5

    return {
        "interval": t,
        "unit_results": unit_results,
        "system_p": avg_p,
        "meets_requirements": avg_p >= data.requirements.required_probability,
    }
