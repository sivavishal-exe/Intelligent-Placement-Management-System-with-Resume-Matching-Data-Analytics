"""
visualizer.py — All Plotly charts for ResumeIQ
Light theme matching app.py and .streamlit/config.toml.
"""

import html
import plotly.graph_objects as go

LIGHT_THEME = dict(
    bg="#F0FDFA",
    surface="rgba(255, 255, 255, 0.74)",
    card="rgba(255, 255, 255, 0.66)",
    border="rgba(15, 118, 110, 0.16)",
    accent="#059669",
    accent2="#0D9488",
    accent3="#D97706",
    danger="#E11D48",
    muted="#475569",
    text="#0F172A",
    heatmap_scale=[[0.0, "rgba(240, 253, 250, 0.90)"], [0.5, "rgba(153, 246, 228, 0.85)"], [1.0, "rgba(13, 148, 136, 0.92)"]],
    gauge_steps=[
        {"range": [0, 40], "color": "rgba(255, 228, 230, 0.88)"},
        {"range": [40, 70], "color": "rgba(254, 243, 199, 0.88)"},
        {"range": [70, 100], "color": "rgba(209, 250, 229, 0.88)"},
    ],
    chip_matched_bg="rgba(209, 250, 229, 0.78)",
    chip_matched_border="rgba(5, 150, 105, 0.35)",
    chip_matched_text="#047857",
    chip_missing_bg="rgba(254, 243, 199, 0.78)",
    chip_missing_border="rgba(217, 119, 6, 0.40)",
    chip_missing_text="#92400E",
)

DARK_THEME = dict(
    bg="#040D12",
    surface="rgba(9, 21, 33, 0.72)",
    card="rgba(9, 21, 33, 0.64)",
    border="rgba(45, 212, 191, 0.18)",
    accent="#34D399",
    accent2="#2DD4BF",
    accent3="#FBBF24",
    danger="#FB7185",
    muted="#94A3B8",
    text="#F1F5F9",
    heatmap_scale=[[0.0, "rgba(15, 23, 42, 0.88)"], [0.5, "rgba(17, 94, 89, 0.88)"], [1.0, "rgba(20, 184, 166, 0.94)"]],
    gauge_steps=[
        {"range": [0, 40], "color": "rgba(76, 5, 25, 0.85)"},
        {"range": [40, 70], "color": "rgba(69, 48, 15, 0.85)"},
        {"range": [70, 100], "color": "rgba(6, 78, 59, 0.85)"},
    ],
    chip_matched_bg="rgba(6, 78, 59, 0.72)",
    chip_matched_border="rgba(52, 211, 153, 0.45)",
    chip_matched_text="#6EE7B7",
    chip_missing_bg="rgba(69, 48, 15, 0.72)",
    chip_missing_border="rgba(251, 191, 36, 0.48)",
    chip_missing_text="#FDE68A",
)

# Backwards-compatible default light-theme constants
BG        = LIGHT_THEME["bg"]
SURFACE   = LIGHT_THEME["surface"]
CARD      = LIGHT_THEME["card"]
BORDER    = LIGHT_THEME["border"]
ACCENT    = LIGHT_THEME["accent"]
ACCENT2   = LIGHT_THEME["accent2"]
ACCENT3   = LIGHT_THEME["accent3"]
DANGER    = LIGHT_THEME["danger"]
MUTED     = LIGHT_THEME["muted"]
TEXT      = LIGHT_THEME["text"]

def get_theme(dark: bool = False) -> dict:
    return DARK_THEME if dark else LIGHT_THEME


def layout_base(dark: bool = False) -> dict:
    t = get_theme(dark)
    return dict(
        paper_bgcolor=t["surface"],
        plot_bgcolor="rgba(0, 0, 0, 0)",
        font=dict(family="sans-serif", color=t["text"], size=11),
        margin=dict(l=20, r=20, t=40, b=20),
    )


LAYOUT_BASE = layout_base(False)


def score_color(score: float, dark: bool = False) -> str:
    t = get_theme(dark)
    if score >= 75:
        return t["accent"]
    elif score >= 50:
        return t["accent3"]
    return t["danger"]


def plot_match_scores(results: list, dark: bool = False) -> go.Figure:
    """Horizontal bar chart of match scores."""
    t = get_theme(dark)
    names = [html.escape(r.get("name", "Candidate").replace("_", " ")[:20]) for r in results]
    scores = [r.get("match_score", 0) for r in results]
    colors = [score_color(s, dark=dark) for s in scores]

    fig = go.Figure(go.Bar(
        x=scores,
        y=names,
        orientation="h",
        marker=dict(color=colors, line=dict(width=0)),
        text=[f"{s}%" for s in scores],
        textposition="outside",
        textfont=dict(color=t["text"], size=11),
    ))

    fig.update_layout(
        **layout_base(dark),
        title=dict(text="Match Score Ranking", font=dict(color=t["text"], size=13), x=0),
        xaxis=dict(
            range=[0, 110],
            showgrid=True, gridcolor=t["border"], gridwidth=1,
            ticksuffix="%", color=t["muted"], zeroline=False,
        ),
        yaxis=dict(
            autorange="reversed",
            showgrid=False, color=t["muted"],
        ),
        height=max(200, len(results) * 52 + 60),
        bargap=0.35,
    )
    return fig


def plot_ats_scores(results: list, dark: bool = False) -> go.Figure:
    """Grouped bar: match score vs ATS score."""
    t = get_theme(dark)
    names = [html.escape(r.get("name", "Candidate").replace("_", " ")[:20]) for r in results]

    fig = go.Figure()
    fig.add_trace(go.Bar(
        name="Match Score",
        x=names,
        y=[r.get("match_score", 0) for r in results],
        marker_color=t["accent"],
        text=[f"{r.get('match_score', 0)}%" for r in results],
        textposition="outside",
        textfont=dict(color=t["text"], size=10),
    ))
    fig.add_trace(go.Bar(
        name="ATS Score",
        x=names,
        y=[r.get("ats_score", 0) for r in results],
        marker_color=t["accent2"],
        text=[f"{r.get('ats_score', 0)}%" for r in results],
        textposition="outside",
        textfont=dict(color=t["text"], size=10),
    ))

    fig.update_layout(
        **layout_base(dark),
        title=dict(text="Match Score vs ATS Score", font=dict(color=t["text"], size=13), x=0),
        barmode="group",
        xaxis=dict(showgrid=False, color=t["muted"]),
        yaxis=dict(
            range=[0, 115],
            showgrid=True, gridcolor=t["border"],
            ticksuffix="%", color=t["muted"], zeroline=False
        ),
        legend=dict(
            font=dict(color=t["text"], size=10),
            bgcolor=t["surface"],
            bordercolor=t["border"],
        ),
        height=340,
        bargap=0.25,
        bargroupgap=0.05,
    )
    return fig


def plot_similarity_bars(results: list, dark: bool = False) -> go.Figure:
    """Horizontal bars for TF-IDF similarity scores."""
    t = get_theme(dark)
    names = [html.escape(r.get("name", "Candidate").replace("_", " ")[:20]) for r in results]
    sims  = [r.get("sim", 0) for r in results]

    fig = go.Figure(go.Bar(
        x=sims,
        y=names,
        orientation="h",
        marker=dict(
            color=sims,
            colorscale=[[0, t["accent2"]], [1, t["accent"]]],
            line=dict(width=0),
        ),
        text=[f"{s}%" for s in sims],
        textposition="outside",
        textfont=dict(color=t["text"], size=11),
    ))

    fig.update_layout(
        **layout_base(dark),
        title=dict(text="TF-IDF Cosine Similarity (×100)", font=dict(color=t["text"], size=13), x=0),
        xaxis=dict(
            range=[0, max(sims or [1]) * 1.25 + 5],
            showgrid=True, gridcolor=t["border"],
            ticksuffix="%", color=t["muted"], zeroline=False,
        ),
        yaxis=dict(autorange="reversed", showgrid=False, color=t["muted"]),
        height=max(200, len(results) * 52 + 60),
        bargap=0.35,
    )
    return fig


def plot_confusion_matrix(cm: dict, dark: bool = False) -> go.Figure:
    """Annotated confusion matrix heatmap."""
    t = get_theme(dark)
    z = [[cm["tp"], cm["fn"]], [cm["fp"], cm["tn"]]]
    total = cm["tp"] + cm["tn"] + cm["fp"] + cm["fn"]
    text = [
        [f"TP<br>{cm['tp']}", f"FN<br>{cm['fn']}"],
        [f"FP<br>{cm['fp']}", f"TN<br>{cm['tn']}"],
    ]
    hover = [
        ["Correctly shortlisted", "Missed candidates"],
        ["False shortlisting",    "Correctly rejected"],
    ]

    fig = go.Figure(go.Heatmap(
        z=z,
        x=["Predicted Positive", "Predicted Negative"],
        y=["Actual Positive", "Actual Negative"],
        text=text,
        texttemplate="%{text}",
        textfont=dict(size=14, color=t["text"], family="sans-serif"),
        hovertext=hover,
        hovertemplate="%{hovertext}<extra></extra>",
        colorscale=t["heatmap_scale"],
        showscale=False,
    ))

    fig.update_layout(
        **layout_base(dark),
        title=dict(text=f"Confusion Matrix — Test Set ({total} samples)", font=dict(color=t["text"], size=13), x=0),
        xaxis=dict(color=t["muted"], side="bottom"),
        yaxis=dict(color=t["muted"], autorange="reversed"),
        height=300,
    )
    return fig


def plot_feature_importance(dark: bool = False) -> go.Figure:
    """Horizontal bar for feature importance (LR coefficients)."""
    t = get_theme(dark)
    features = [
        "Education level",
        "Role title match",
        "Experience years",
        "TF-IDF cosine sim.",
        "Skill keyword overlap",
    ]
    values = [0.091, 0.134, 0.189, 0.274, 0.312]
    colors = ["#38bdf8", t["danger"], t["accent3"], t["accent2"], t["accent"]]

    fig = go.Figure(go.Bar(
        x=values,
        y=features,
        orientation="h",
        marker=dict(color=colors, line=dict(width=0)),
        text=[f"{v:.3f}" for v in values],
        textposition="outside",
        textfont=dict(color=t["text"], size=11),
    ))

    fig.update_layout(
        **layout_base(dark),
        title=dict(text="Feature Importance (Logistic Regression Coefficients)", font=dict(color=t["text"], size=13), x=0),
        xaxis=dict(
            range=[0, 0.38],
            showgrid=True, gridcolor=t["border"], color=t["muted"], zeroline=False
        ),
        yaxis=dict(showgrid=False, color=t["muted"]),
        height=300,
        bargap=0.4,
    )
    return fig


def plot_ats_gauge(score: int, dark: bool = False) -> go.Figure:
    """Donut gauge for ATS score."""
    t = get_theme(dark)
    safe_score = max(0, min(int(round(score)), 100))
    color = score_color(safe_score, dark=dark)

    fig = go.Figure(go.Pie(
        values=[safe_score, 100 - safe_score],
        hole=0.72,
        marker=dict(colors=[color, t["border"]]),
        textinfo="none",
        hoverinfo="none",
        sort=False,
    ))

    fig.add_annotation(
        text=f"<b>{safe_score}</b>",
        x=0.5, y=0.55,
        font=dict(size=22, color=color, family="sans-serif"),
        showarrow=False,
    )
    fig.add_annotation(
        text="ATS",
        x=0.5, y=0.38,
        font=dict(size=10, color=t["muted"]),
        showarrow=False,
    )

    layout = {**layout_base(dark), "showlegend": False, "height": 160}
    layout["margin"] = dict(l=10, r=10, t=10, b=10)  # override layout_base margin
    fig.update_layout(**layout)
    return fig
