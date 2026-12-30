"""Extra ResumeIQ tabs: skill gap + courses, semantic (DistilBERT) match, placement readiness.

Uses the same result dicts your app.py already builds (score_candidate output + "name" + "text").
"""
import html
import os
import re

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from utils.course_recommender import recommend
from utils.placement_predictor import PlacementPredictor
from utils.semantic_matcher import SemanticMatcher, hybrid_score
from utils.skill_gap import analyze, market_gap
from utils.supabase_db import get_active_database
from utils.visualizer import get_theme, layout_base

REAL_DATA_PATH = "data/placements.csv"  # optional: columns = cgpa, skills_count, certifications, projects, internships, backlogs, placed


@st.cache_resource(show_spinner="Loading DistilBERT model (first run only)...")
def get_matcher():
    return SemanticMatcher()


@st.cache_resource(show_spinner="Training placement model...")
def get_predictor():
    p = PlacementPredictor()
    if os.path.exists(REAL_DATA_PATH):
        try:
            return p, p.train(pd.read_csv(REAL_DATA_PATH)), "real"
        except Exception as exc:
            return p, {**p.train(), "warning": f"Could not use {REAL_DATA_PATH}: {exc}"}, "synthetic"
    try:
        active_db, _ = get_active_database()
        db_df = active_db.get_training_dataframe()
        if len(db_df) >= 10 and db_df["placed"].nunique() >= 2:
            return p, p.train(db_df), "database"
    except Exception:
        pass
    return p, p.train(), "synthetic"


def _pick(results, key):
    idx = st.selectbox(
        "Candidate",
        range(len(results)),
        format_func=lambda i: results[i].get("name", f"Candidate {i + 1}"),
        key=key,
    )
    return idx, results[idx]


def _chips(items, style):
    return "".join(
        f"<span style='{style}'>{html.escape(str(s))}</span>" for s in items
    ) or "<span style='color:#64748B'>none</span>"


def render_skill_gap_tab(results, jd_skills, dark: bool = False):
    if not results:
        st.info("Upload resumes and analyze a job description first.")
        return
    t = get_theme(dark)
    lb = layout_base(dark)
    matcher = get_matcher()
    _, r = _pick(results, "gap_candidate")
    gap = analyze(r.get("all_skills", []), jd_skills, matcher)

    c1, c2, c3 = st.columns(3)
    c1.metric("Skills matched", f'{gap["match_pct"]}%')
    c2.metric("Skill gap", f'{gap["gap_pct"]}%')
    c3.metric("Counting related skills", f'{gap["semantic_coverage_pct"]}%')

    st.markdown("**Matched**")
    st.markdown(_chips(gap["matched"], f"background:{t['chip_matched_bg']};border:1px solid {t['chip_matched_border']};color:{t['chip_matched_text']};border-radius:6px;padding:3px 10px;margin:3px;display:inline-block;font-size:0.8rem"), unsafe_allow_html=True)
    st.markdown("**Missing**")
    st.markdown(_chips(gap["missing"], f"background:{t['chip_missing_bg']};border:1px dashed {t['chip_missing_border']};color:{t['chip_missing_text']};border-radius:6px;padding:3px 10px;margin:3px;display:inline-block;font-size:0.8rem"), unsafe_allow_html=True)
    for skill, (have, sim) in gap["related"].items():
        st.caption(f"{skill} is close to {r['name']}'s {have} (similarity {sim})")

    if gap["missing"]:
        st.markdown("**Suggested courses**")
        for skill, courses in recommend(gap["missing"]).items():
            for c in courses:
                st.markdown(f'- **{skill}**: [{c["title"]}]({c["link"]}) · {c["provider"]}')

    # Cohort view: how many of the uploaded candidates have each required skill
    if jd_skills:
        skill_sets = [
            {sk.strip().lower() for sk in x.get("all_skills", [])}
            for x in results
        ]
        cov = {
            s: round(100 * sum(s.strip().lower() in sks for sks in skill_sets) / len(results), 1)
            for s in jd_skills
        }
        cov = dict(sorted(cov.items(), key=lambda kv: kv[1]))
        fig = go.Figure(go.Bar(x=list(cov.values()), y=list(cov.keys()), orientation="h", marker_color=t["accent2"]))
        fig.update_layout(**lb, title=dict(text="Cohort coverage of required skills (% of candidates)", font=dict(color=t["text"])),
                          height=max(260, 28 * len(cov) + 80),
                          xaxis=dict(range=[0, 100], gridcolor=t["border"], color=t["muted"]),
                          yaxis=dict(color=t["muted"]))
        st.plotly_chart(fig, width="stretch", theme=None, key="skill_gap_cohort_chart", config={"displayModeBar": False})

        gap_rows = market_gap([jd_skills], [x.get("all_skills", []) for x in results], top=8)
        if gap_rows:
            mg_df = pd.DataFrame(gap_rows)
            fig_mg = go.Figure()
            fig_mg.add_bar(name="JD Demand %", x=mg_df["skill"], y=mg_df["demand_pct"], marker_color=t["accent2"])
            fig_mg.add_bar(name="Candidate Supply %", x=mg_df["skill"], y=mg_df["supply_pct"], marker_color=t["accent"])
            fig_mg.update_layout(
                **lb,
                barmode="group",
                title=dict(text="Skill Demand vs Cohort Supply Gap", font=dict(color=t["text"])),
                xaxis=dict(color=t["muted"]),
                yaxis=dict(range=[0, 105], gridcolor=t["border"], color=t["muted"]),
                legend=dict(font=dict(color=t["text"])),
                height=300,
            )
            st.plotly_chart(fig_mg, width="stretch", theme=None, key="skill_gap_market_chart", config={"displayModeBar": False})


def render_semantic_tab(results, jd_text, dark: bool = False):
    if not results:
        st.info("Upload resumes and analyze a job description first.")
        return
    t = get_theme(dark)
    lb = layout_base(dark)
    matcher = get_matcher()
    rows = []
    for r in results:
        sem = matcher.score(r.get("text", ""), jd_text)
        skill_score = r.get("skill_score", 0)
        rows.append({"Candidate": r["name"], "TF-IDF sim": r.get("sim", 0), "Semantic": sem,
                     "Skill overlap": skill_score, "Hybrid": hybrid_score(sem, skill_score)})
    df = pd.DataFrame(rows).sort_values("Hybrid", ascending=False)

    if matcher.backend != "distilbert":
        st.info("DistilBERT is not installed, so this tab is using the TF-IDF fallback. Run: pip install sentence-transformers")
    else:
        st.caption("Model: multi-qa-distilbert-cos-v1. Hybrid = 70% meaning + 30% exact skill overlap.")

    fig = go.Figure()
    fig.add_bar(name="TF-IDF", x=df["Candidate"], y=df["TF-IDF sim"], marker_color=t["muted"])
    fig.add_bar(name="Semantic", x=df["Candidate"], y=df["Semantic"], marker_color=t["accent"])
    fig.add_bar(name="Hybrid", x=df["Candidate"], y=df["Hybrid"], marker_color=t["accent2"])
    fig.update_layout(**lb, barmode="group",
                      title=dict(text="TF-IDF vs semantic vs hybrid", font=dict(color=t["text"])),
                      xaxis=dict(color=t["muted"]),
                      yaxis=dict(range=[0, 100], gridcolor=t["border"], color=t["muted"]),
                      legend=dict(font=dict(color=t["text"])))
    st.plotly_chart(fig, width="stretch", theme=None, key="semantic_comparison_chart", config={"displayModeBar": False})
    st.dataframe(df, width="stretch", hide_index=True)


def _guess(text, pattern, cap):
    return min(len(re.findall(pattern, text, re.IGNORECASE)), cap)


def render_readiness_tab(results, dark: bool = False):
    if not results:
        st.info("Upload resumes and analyze a job description first.")
        return
    theme = get_theme(dark)
    lb = layout_base(dark)
    model, metrics, source = get_predictor()
    if "warning" in metrics:
        st.warning(metrics["warning"])
    idx, r = _pick(results, "ready_candidate")
    uid = r.get("uid", idx)
    t = r.get("text", "")

    m = re.search(r"\b(?:cgpa|gpa)\b\D{0,10}(\d+(?:\.\d+)?)", t, re.IGNORECASE)
    raw_cgpa = float(m.group(1)) if m else None
    cgpa_guess = round(raw_cgpa, 1) if raw_cgpa is not None and 5.0 <= raw_cgpa <= 10.0 else 7.5

    st.caption(("Trained on your placement CSV records." if source == "real" else
                "Trained live on SQLite campus placement records." if source == "database" else
                "Demo model trained on synthetic data. Put real records in data/placements.csv for your final result.")
               + " Fields are pre-filled from the resume where possible.")
    a, b, c = st.columns(3)
    cgpa = a.slider("CGPA", 5.0, 10.0, cgpa_guess, 0.1, key=f"cgpa_{uid}")
    projects = b.number_input("Projects", 0, 15, _guess(t, r"\bproject", 5), key=f"proj_{uid}")
    interns = c.number_input("Internships", 0, 10, 1 if r.get("has_internship") else 0, key=f"int_{uid}")
    d, e, _ = st.columns(3)
    certs = d.number_input("Certifications", 0, 15, _guess(t, r"certif", 5), key=f"cert_{uid}")
    backlogs = e.number_input("Backlogs", 0, 10, 0, key=f"back_{uid}")

    student = {"cgpa": cgpa, "skills_count": len(r.get("all_skills", [])), "certifications": certs,
               "projects": projects, "internships": interns, "backlogs": backlogs}
    prob = model.predict(student)

    g = go.Figure(go.Indicator(mode="gauge+number", value=prob, number={"suffix": "%", "font": {"color": theme["text"]}},
                               title={"text": "Placement probability", "font": {"color": theme["text"]}},
                               gauge={"axis": {"range": [0, 100], "tickcolor": theme["muted"]},
                                      "bar": {"color": theme["accent2"]},
                                      "steps": theme["gauge_steps"]}))
    g.update_layout(**lb, height=280)
    st.plotly_chart(g, width="stretch", theme=None, key="readiness_gauge", config={"displayModeBar": False})

    left, right = st.columns(2)
    imp = model.feature_importance()
    f1 = go.Figure(go.Bar(x=list(imp.values())[::-1], y=list(imp.keys())[::-1], orientation="h", marker_color=theme["accent2"]))
    f1.update_layout(**lb, title=dict(text="What drives placement (global)", font=dict(color=theme["text"])),
                     xaxis=dict(gridcolor=theme["border"], color=theme["muted"]),
                     yaxis=dict(color=theme["muted"]), height=300)
    left.plotly_chart(f1, width="stretch", theme=None, key="readiness_global_imp", config={"displayModeBar": False})

    local = model.explain(student)
    if local:
        f2 = go.Figure(go.Bar(x=list(local.values())[::-1], y=list(local.keys())[::-1], orientation="h",
                              marker_color=[theme["accent"] if v >= 0 else theme["danger"] for v in list(local.values())[::-1]]))
        f2.update_layout(**lb, title=dict(text=f"Why this score for {html.escape(r['name'])} (green helps, red hurts)", font=dict(color=theme["text"])),
                         xaxis=dict(gridcolor=theme["border"], color=theme["muted"]),
                         yaxis=dict(color=theme["muted"]), height=300)
        right.plotly_chart(f2, width="stretch", theme=None, key="readiness_local_imp", config={"displayModeBar": False})
    else:
        right.info("Per-student explanation requires XGBoost.")

    with st.expander("Model metrics (held-out test set)"):
        st.json(metrics)
