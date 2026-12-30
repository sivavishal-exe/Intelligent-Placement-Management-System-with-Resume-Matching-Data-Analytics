"""Skill gap analyzer: what the job needs vs what the resume has."""
from __future__ import annotations

import numpy as np


def analyze(resume_skills: list[str], job_skills: list[str], matcher=None,
            related_threshold: float = 0.55) -> dict:
    """Compare skill lists (plug in the lists your nlp_engine already extracts).

    Returns matched, missing, related (semantic near-matches), and percentages.
    `related` only works when `matcher` uses the distilbert backend.
    """
    have = {s.strip().lower(): s for s in resume_skills if s.strip()}
    need = {s.strip().lower(): s for s in job_skills if s.strip()}

    matched = [need[k] for k in need if k in have]
    missing = [need[k] for k in need if k not in have]

    related: dict[str, tuple[str, float]] = {}
    if missing and have and matcher is not None and matcher.backend == "distilbert":
        have_list = list(have.values())
        sims = matcher.embed(missing) @ matcher.embed(have_list).T
        for i, skill in enumerate(missing):
            j = int(np.argmax(sims[i]))
            if sims[i, j] >= related_threshold:
                related[skill] = (have_list[j], round(float(sims[i, j]), 2))

    if not need:
        return {
            "matched": [],
            "missing": [],
            "related": {},
            "match_pct": 0.0,
            "gap_pct": 0.0,
            "semantic_coverage_pct": 0.0,
        }

    total = len(need)
    exact_pct = round(100 * len(matched) / total, 1)
    partial_pct = round(100 * (len(matched) + 0.5 * len(related)) / total, 1)
    return {
        "matched": matched,
        "missing": missing,
        "related": related,
        "match_pct": exact_pct,
        "gap_pct": round(100 - exact_pct, 1),
        "semantic_coverage_pct": partial_pct,
    }


def market_gap(all_job_skills: list[list[str]], all_student_skills: list[list[str]], top: int = 10) -> list[dict]:
    """Demand vs supply across the whole campus (feeds the analytics bar chart)."""
    jobs_n, studs_n = len(all_job_skills) or 1, len(all_student_skills) or 1
    demand: dict[str, int] = {}
    supply: dict[str, int] = {}
    for skills in all_job_skills:
        for s in {x.lower() for x in skills}:
            demand[s] = demand.get(s, 0) + 1
    for skills in all_student_skills:
        for s in {x.lower() for x in skills}:
            supply[s] = supply.get(s, 0) + 1
    rows = [{"skill": s, "demand_pct": round(100 * d / jobs_n, 1),
             "supply_pct": round(100 * supply.get(s, 0) / studs_n, 1)} for s, d in demand.items()]
    for r in rows:
        r["gap"] = round(r["demand_pct"] - r["supply_pct"], 1)
    return sorted(rows, key=lambda r: r["gap"], reverse=True)[:top]
