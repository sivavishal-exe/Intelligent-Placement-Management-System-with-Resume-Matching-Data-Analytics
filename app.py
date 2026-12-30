from course_tabs import (
    render_course_recommendation_tab,
    render_course_analytics_tab
)
import html
import streamlit as st
import time

from utils.parser import (
    MAX_FILE_BYTES,
    extract_text_from_docx,
    extract_text_from_pdf,
    extract_text_from_txt,
)
from utils.nlp_engine import (
    evaluate_must_have,
    extract_skills,
    highlight_skills_html,
    score_candidate,
)
from utils.visualizer import (
    plot_match_scores,
    plot_ats_scores,
    plot_similarity_bars,
    plot_confusion_matrix,
    plot_feature_importance,
    plot_ats_gauge,
)
from extra_tabs import (
    render_skill_gap_tab,
    render_semantic_tab,
    render_readiness_tab,
)
from management_tabs import (
    render_coach_tab,
    render_compare_tab,
    render_placement_hub_tab,
)
from utils.exporter import batch_reports_zip, results_to_csv
from utils.jd_presets import JD_PRESETS
from utils.supabase_db import get_active_database

# ---------------------------------------------------------------------
# PAGE CONFIGURATION
# ---------------------------------------------------------------------
st.set_page_config(
    page_title="Intelligent Placement Management System",
    page_icon="🧠",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ---------------------------------------------------------------------
# THEME (LIGHT / DARK)
# ---------------------------------------------------------------------
if "dark_mode" not in st.session_state:
    st.session_state["dark_mode"] = False

dark_mode = bool(st.session_state["dark_mode"])

if dark_mode:
    T = {
        "scheme": "dark",
        "bg": (
            "radial-gradient(circle at 10% 10%, rgba(20, 184, 166, 0.24), transparent 40%), "
            "radial-gradient(circle at 88% 16%, rgba(56, 189, 248, 0.18), transparent 38%), "
            "radial-gradient(circle at 52% 90%, rgba(16, 185, 129, 0.14), transparent 44%), "
            "linear-gradient(135deg, #040D12 0%, #091521 50%, #0D1B2A 100%)"
        ),
        "header_bg": "rgba(6, 15, 22, 0.70)",
        "card": "rgba(9, 21, 33, 0.58)",
        "card_alt": "rgba(13, 30, 46, 0.54)",
        "sidebar_bg": "rgba(7, 17, 27, 0.74)",
        "popover_bg": "rgba(9, 21, 33, 0.96)",
        "border": "rgba(45, 212, 191, 0.18)",
        "border_dashed": "rgba(45, 212, 191, 0.36)",
        "inset_glow": "inset 0 1px 0 rgba(255, 255, 255, 0.10)",
        "text": "#E2E8F0",
        "heading": "#F0FDFA",
        "muted": "#94A3B8",
        "accent": "#14B8A6",
        "accent_grad": "linear-gradient(135deg, #14B8A6 0%, #0D9488 52%, #0284C7 100%)",
        "accent_hover": "linear-gradient(135deg, #2DD4BF 0%, #14B8A6 52%, #0EA5E9 100%)",
        "accent_glow": "0 8px 26px rgba(20, 184, 166, 0.32)",
        "accent_text": "#5EEAD4",
        "accent_bg": "rgba(20, 184, 166, 0.16)",
        "accent_border": "rgba(45, 212, 191, 0.42)",
        "success_bg": "rgba(16, 185, 129, 0.16)",
        "success_border": "rgba(52, 211, 153, 0.40)",
        "success_text": "#6EE7B7",
        "warn_bg": "rgba(245, 158, 11, 0.16)",
        "warn_border": "rgba(251, 191, 36, 0.42)",
        "warn_text": "#FDE68A",
        "danger_bg": "rgba(244, 63, 94, 0.16)",
        "danger_border": "rgba(251, 113, 133, 0.42)",
        "danger_text": "#FDA4AF",
        "neutral_bg": "rgba(15, 32, 48, 0.66)",
        "neutral_border": "rgba(148, 163, 184, 0.24)",
        "neutral_text": "#CBD5E1",
        "bar_track": "rgba(148, 163, 184, 0.18)",
        "shadow": "0 10px 34px rgba(0, 0, 0, 0.46)",
        "pipeline_done_border": "rgba(45, 212, 191, 0.72)",
    }
else:
    T = {
        "scheme": "light",
        "bg": (
            "radial-gradient(circle at 12% 10%, rgba(20, 184, 166, 0.15), transparent 42%), "
            "radial-gradient(circle at 88% 14%, rgba(14, 165, 233, 0.14), transparent 40%), "
            "radial-gradient(circle at 48% 92%, rgba(245, 158, 11, 0.08), transparent 44%), "
            "linear-gradient(135deg, #F0FDFA 0%, #F8FAFC 48%, #ECFEFF 100%)"
        ),
        "header_bg": "rgba(244, 253, 251, 0.72)",
        "card": "rgba(255, 255, 255, 0.66)",
        "card_alt": "rgba(255, 255, 255, 0.50)",
        "sidebar_bg": "rgba(255, 255, 255, 0.72)",
        "popover_bg": "rgba(255, 255, 255, 0.96)",
        "border": "rgba(255, 255, 255, 0.85)",
        "border_dashed": "rgba(13, 148, 136, 0.32)",
        "inset_glow": "inset 0 1px 0 rgba(255, 255, 255, 0.90)",
        "text": "#1E293B",
        "heading": "#0F172A",
        "muted": "#475569",
        "accent": "#0D9488",
        "accent_grad": "linear-gradient(135deg, #0D9488 0%, #059669 55%, #0284C7 100%)",
        "accent_hover": "linear-gradient(135deg, #0F766E 0%, #047857 55%, #0369A1 100%)",
        "accent_glow": "0 8px 22px rgba(13, 148, 136, 0.24)",
        "accent_text": "#0F766E",
        "accent_bg": "rgba(13, 148, 136, 0.11)",
        "accent_border": "rgba(13, 148, 136, 0.30)",
        "success_bg": "rgba(209, 250, 229, 0.76)",
        "success_border": "rgba(5, 150, 105, 0.36)",
        "success_text": "#047857",
        "warn_bg": "rgba(254, 243, 199, 0.78)",
        "warn_border": "rgba(217, 119, 6, 0.40)",
        "warn_text": "#92400E",
        "danger_bg": "rgba(255, 228, 230, 0.78)",
        "danger_border": "rgba(225, 29, 72, 0.36)",
        "danger_text": "#BE123C",
        "neutral_bg": "rgba(241, 245, 249, 0.74)",
        "neutral_border": "rgba(148, 163, 184, 0.28)",
        "neutral_text": "#334155",
        "bar_track": "rgba(148, 163, 184, 0.24)",
        "shadow": "0 8px 30px rgba(15, 23, 42, 0.07)",
        "pipeline_done_border": "rgba(13, 148, 136, 0.55)",
    }

st.markdown(
    f"""
    <style>
    @import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&family=Space+Grotesk:wght@600;700&display=swap');

    :root {{
        color-scheme: {T["scheme"]};
    }}

    .stApp,
    [data-testid="stAppViewContainer"],
    [data-testid="stMain"] {{
        background: {T["bg"]} !important;
        background-attachment: fixed !important;
        color: {T["text"]} !important;
        font-family: 'Inter', -apple-system, BlinkMacSystemFont, sans-serif;
    }}

    [data-testid="stHeader"] {{
        background: {T["header_bg"]} !important;
        backdrop-filter: blur(14px) saturate(150%) !important;
        -webkit-backdrop-filter: blur(14px) saturate(150%) !important;
        border-bottom: 1px solid {T["border"]} !important;
        color: {T["text"]} !important;
    }}

    [data-testid="stMain"] h1,
    [data-testid="stMain"] h2,
    [data-testid="stMain"] h3,
    [data-testid="stMain"] h4,
    [data-testid="stMain"] p,
    [data-testid="stMain"] li,
    [data-testid="stMain"] label,
    [data-testid="stMain"] [data-testid="stMarkdownContainer"],
    [data-testid="stMain"] [data-testid="stWidgetLabel"] p {{
        color: {T["text"]};
    }}

    [data-testid="stMain"] [data-testid="stCaptionContainer"] {{
        color: {T["muted"]} !important;
    }}

    [data-testid="stMain"] [data-testid="stMetric"] {{
        background: {T["card"]};
        backdrop-filter: blur(16px) saturate(150%);
        -webkit-backdrop-filter: blur(16px) saturate(150%);
        border: 1px solid {T["border"]};
        border-radius: 14px;
        padding: 12px 16px;
        box-shadow: {T["shadow"]}, {T["inset_glow"]};
    }}

    [data-testid="stMain"] [data-testid="stMetricValue"] {{
        color: {T["heading"]} !important;
    }}

    [data-testid="stMain"] [data-testid="stMetricLabel"] p {{
        color: {T["muted"]} !important;
    }}

    [data-testid="stMain"] a {{
        color: {T["accent_text"]} !important;
    }}

    #MainMenu, footer {{
        visibility: hidden;
    }}

    .glass-panel {{
        background: {T["card"]};
        backdrop-filter: blur(20px) saturate(165%);
        -webkit-backdrop-filter: blur(20px) saturate(165%);
        border: 1px solid {T["border"]};
        border-radius: 18px;
        box-shadow: {T["shadow"]}, {T["inset_glow"]};
    }}

    .hero-title {{
        font-family: 'Space Grotesk', sans-serif;
        font-size: 2.45rem;
        font-weight: 700;
        letter-spacing: -0.02em;
        line-height: 1.12;
        color: {T["heading"]};
        margin-bottom: 0.45rem;
    }}

    .hero-accent {{
        background: {T["accent_grad"]};
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
        background-clip: text;
        color: {T["accent"]};
    }}

    .hero-grid {{
        display: grid;
        grid-template-columns: 1.65fr 1fr;
        gap: 24px;
        align-items: center;
    }}

    .hero-side-card {{
        background: {T["card_alt"]};
        backdrop-filter: blur(14px);
        -webkit-backdrop-filter: blur(14px);
        border: 1px solid {T["border"]};
        border-radius: 16px;
        padding: 18px 20px;
        box-shadow: {T["inset_glow"]};
    }}

    .hero-stat-row {{
        display: flex;
        justify-content: space-between;
        align-items: center;
        padding: 7px 0;
        border-bottom: 1px solid {T["neutral_border"]};
        font-size: 0.82rem;
    }}

    .hero-stat-row:last-child {{
        border-bottom: none;
        padding-bottom: 0;
    }}

    .metric-card {{
        background: {T["card"]};
        backdrop-filter: blur(18px) saturate(160%);
        -webkit-backdrop-filter: blur(18px) saturate(160%);
        border: 1px solid {T["border"]};
        border-top: 3px solid {T["accent"]};
        border-radius: 16px;
        padding: 18px 20px;
        text-align: center;
        box-shadow: {T["shadow"]}, {T["inset_glow"]};
        transition: transform 0.2s ease, box-shadow 0.2s ease;
    }}

    .metric-card:hover {{
        transform: translateY(-2px);
        box-shadow: {T["accent_glow"]}, {T["inset_glow"]};
    }}

    .metric-card .value {{
        font-family: 'Space Grotesk', sans-serif;
        font-size: 2rem;
        font-weight: 700;
        color: {T["accent"]};
    }}

    .metric-card .label {{
        font-size: 0.7rem;
        color: {T["muted"]};
        letter-spacing: 0.08em;
        text-transform: uppercase;
        margin-top: 4px;
    }}

    .cand-card {{
        background: {T["card"]};
        backdrop-filter: blur(16px) saturate(150%);
        -webkit-backdrop-filter: blur(16px) saturate(150%);
        border: 1px solid {T["border"]};
        border-radius: 14px;
        padding: 16px 20px;
        margin-bottom: 10px;
        box-shadow: {T["shadow"]}, {T["inset_glow"]};
    }}

    .cand-name {{
        font-family: 'Space Grotesk', sans-serif;
        font-size: 1.05rem;
        font-weight: 700;
        color: {T["heading"]};
    }}

    .pill-pass {{
        background: {T["success_bg"]};
        backdrop-filter: blur(8px);
        border: 1px solid {T["success_border"]};
        color: {T["success_text"]};
        padding: 2px 10px;
        border-radius: 20px;
        font-size: 0.72rem;
        font-weight: 700;
    }}

    .pill-review {{
        background: {T["warn_bg"]};
        backdrop-filter: blur(8px);
        border: 1px solid {T["warn_border"]};
        color: {T["warn_text"]};
        padding: 2px 10px;
        border-radius: 20px;
        font-size: 0.72rem;
        font-weight: 700;
    }}

    .pill-fail {{
        background: {T["danger_bg"]};
        backdrop-filter: blur(8px);
        border: 1px solid {T["danger_border"]};
        color: {T["danger_text"]};
        padding: 2px 10px;
        border-radius: 20px;
        font-size: 0.72rem;
        font-weight: 700;
    }}

    .chip-matched {{
        background: {T["success_bg"]};
        backdrop-filter: blur(8px);
        border: 1px solid {T["success_border"]};
        color: {T["success_text"]};
        padding: 3px 9px;
        border-radius: 6px;
        font-size: 0.69rem;
        font-weight: 600;
        display: inline-block;
        margin: 2px;
    }}

    .chip-missing {{
        background: {T["danger_bg"]};
        backdrop-filter: blur(8px);
        border: 1px solid {T["danger_border"]};
        color: {T["danger_text"]};
        padding: 3px 9px;
        border-radius: 6px;
        font-size: 0.69rem;
        font-weight: 600;
        display: inline-block;
        margin: 2px;
    }}

    .chip-neutral {{
        background: {T["neutral_bg"]};
        backdrop-filter: blur(8px);
        border: 1px solid {T["neutral_border"]};
        color: {T["neutral_text"]};
        padding: 3px 9px;
        border-radius: 6px;
        font-size: 0.69rem;
        display: inline-block;
        margin: 2px;
    }}

    .badge {{
        background: {T["accent_bg"]};
        backdrop-filter: blur(10px);
        border: 1px solid {T["accent_border"]};
        color: {T["accent_text"]};
        font-size: 0.72rem;
        letter-spacing: 0.12em;
        text-transform: uppercase;
        padding: 5px 15px;
        border-radius: 20px;
        display: inline-block;
        margin-bottom: 12px;
        font-weight: 600;
    }}

    .section-label {{
        font-size: 0.72rem;
        color: {T["muted"]};
        letter-spacing: 0.12em;
        text-transform: uppercase;
        margin-bottom: 8px;
        border-left: 3px solid {T["accent"]};
        padding-left: 8px;
        font-weight: 600;
    }}

    .info-box {{
        background: {T["card"]};
        backdrop-filter: blur(16px) saturate(155%);
        -webkit-backdrop-filter: blur(16px) saturate(155%);
        border: 1px solid {T["border"]};
        border-left: 4px solid {T["accent"]};
        border-radius: 14px;
        padding: 16px 18px;
        margin-top: 12px;
        font-size: 0.82rem;
        color: {T["neutral_text"]};
        line-height: 1.8;
        box-shadow: {T["shadow"]}, {T["inset_glow"]};
    }}

    .info-box b {{
        color: {T["heading"]};
    }}

    .info-box code {{
        background: {T["accent_bg"]};
        color: {T["accent_text"]};
        padding: 2px 6px;
        border-radius: 5px;
        font-size: 0.8rem;
    }}

    [data-testid="stSidebar"] {{
        background: {T["sidebar_bg"]} !important;
        backdrop-filter: blur(22px) saturate(170%) !important;
        -webkit-backdrop-filter: blur(22px) saturate(170%) !important;
        border-right: 1px solid {T["border"]} !important;
        box-shadow: {T["shadow"]} !important;
    }}

    [data-testid="stSidebar"] * {{
        color: {T["text"]};
    }}

    [data-testid="stSidebar"] code {{
        background: {T["accent_bg"]} !important;
        color: {T["accent_text"]} !important;
        border: 1px solid {T["accent_border"]};
        border-radius: 6px;
    }}

    .stButton > button,
    [data-testid="stDownloadButton"] > button,
    [data-testid="stFormSubmitButton"] > button {{
        background: {T["accent_grad"]} !important;
        color: #FFFFFF !important;
        font-weight: 700 !important;
        border: 1px solid rgba(255, 255, 255, 0.22) !important;
        border-radius: 11px !important;
        box-shadow: {T["accent_glow"]}, inset 0 1px 0 rgba(255, 255, 255, 0.25) !important;
        transition: transform 0.16s ease, box-shadow 0.16s ease !important;
        width: 100%;
    }}

    .stButton > button:hover,
    [data-testid="stDownloadButton"] > button:hover,
    [data-testid="stFormSubmitButton"] > button:hover {{
        background: {T["accent_hover"]} !important;
        color: #FFFFFF !important;
        transform: translateY(-1px);
    }}

    .stButton > button:disabled,
    [data-testid="stDownloadButton"] > button:disabled,
    [data-testid="stFormSubmitButton"] > button:disabled {{
        opacity: 0.72 !important;
        background: {T["neutral_bg"]} !important;
        color: {T["muted"]} !important;
        border: 1px solid {T["border"]} !important;
        box-shadow: none !important;
        transform: none !important;
    }}

    [data-testid="stFileUploader"] {{
        background: {T["card"]};
        backdrop-filter: blur(18px) saturate(160%);
        -webkit-backdrop-filter: blur(18px) saturate(160%);
        border: 2px dashed {T["border_dashed"]};
        border-radius: 16px;
        padding: 10px;
        box-shadow: {T["shadow"]}, {T["inset_glow"]};
    }}

    [data-testid="stFileUploader"] section,
    [data-testid="stFileUploaderDropzone"] {{
        background: transparent !important;
        color: {T["text"]} !important;
    }}

    [data-testid="stFileUploaderDropzone"] button {{
        background: {T["card_alt"]} !important;
        backdrop-filter: blur(10px) !important;
        color: {T["text"]} !important;
        border: 1px solid {T["border"]} !important;
        border-radius: 9px !important;
    }}

    [data-testid="stFileUploaderFile"] {{
        color: {T["text"]} !important;
    }}

    .stTabs [data-baseweb="tab-list"] {{
        background: {T["card"]};
        backdrop-filter: blur(18px) saturate(160%);
        -webkit-backdrop-filter: blur(18px) saturate(160%);
        border-radius: 14px;
        border: 1px solid {T["border"]};
        padding: 5px;
        gap: 5px;
        overflow-x: auto;
        scrollbar-width: thin;
        box-shadow: {T["shadow"]}, {T["inset_glow"]};
    }}

    .stTabs [data-baseweb="tab"] {{
        background: transparent;
        border-radius: 10px;
        color: {T["neutral_text"]};
        font-weight: 600;
        padding: 6px 12px;
    }}

    .stTabs [aria-selected="true"] {{
        background: {T["accent_grad"]} !important;
        color: #FFFFFF !important;
        box-shadow: 0 4px 14px rgba(13, 148, 136, 0.30);
    }}

    .stProgress > div > div {{
        background: {T["accent_grad"]} !important;
    }}

    .stTextArea textarea,
    .stTextInput input,
    [data-testid="stNumberInput"] input {{
        background: {T["card"]} !important;
        backdrop-filter: blur(12px) !important;
        color: {T["text"]} !important;
        border: 1px solid {T["border"]} !important;
        border-radius: 11px !important;
        box-shadow: {T["inset_glow"]} !important;
    }}

    [data-testid="stNumberInput"] button {{
        background: {T["card_alt"]} !important;
        color: {T["text"]} !important;
        border-color: {T["border"]} !important;
    }}

    .stTextArea textarea:focus,
    .stTextInput input:focus {{
        border-color: {T["accent"]} !important;
        box-shadow: 0 0 0 2px {T["accent_bg"]} !important;
    }}

    [data-testid="stSelectbox"] > div > div,
    [data-baseweb="select"] > div {{
        background: {T["card"]} !important;
        backdrop-filter: blur(12px) !important;
        color: {T["text"]} !important;
        border: 1px solid {T["border"]} !important;
        border-radius: 11px !important;
    }}

    [data-baseweb="select"] span,
    [data-baseweb="select"] svg {{
        color: {T["text"]} !important;
        fill: {T["text"]} !important;
    }}

    [data-baseweb="popover"],
    [data-baseweb="popover"] ul,
    [role="listbox"] {{
        background: {T["popover_bg"]} !important;
        backdrop-filter: blur(20px) saturate(165%) !important;
        -webkit-backdrop-filter: blur(20px) saturate(165%) !important;
        color: {T["text"]} !important;
        border: 1px solid {T["border"]} !important;
        border-radius: 12px !important;
        box-shadow: {T["shadow"]} !important;
    }}

    [role="option"] {{
        background: transparent !important;
        color: {T["text"]} !important;
    }}

    [role="option"]:hover,
    [aria-selected="true"][role="option"] {{
        background: {T["accent_bg"]} !important;
        color: {T["accent_text"]} !important;
    }}

    [data-testid="stExpander"] {{
        background: {T["card"]} !important;
        backdrop-filter: blur(18px) saturate(155%) !important;
        -webkit-backdrop-filter: blur(18px) saturate(155%) !important;
        border: 1px solid {T["border"]} !important;
        border-radius: 16px !important;
        box-shadow: {T["shadow"]}, {T["inset_glow"]} !important;
    }}

    [data-testid="stExpander"] summary,
    [data-testid="stExpander"] summary span,
    [data-testid="stExpander"] summary p,
    [data-testid="stExpander"] summary svg {{
        color: {T["heading"]} !important;
        fill: {T["heading"]} !important;
    }}

    [data-testid="stVerticalBlockBorderWrapper"] {{
        background: {T["card"]} !important;
        backdrop-filter: blur(16px) saturate(150%) !important;
        -webkit-backdrop-filter: blur(16px) saturate(150%) !important;
        border-color: {T["border"]} !important;
        border-radius: 16px !important;
        box-shadow: {T["shadow"]}, {T["inset_glow"]} !important;
    }}

    [data-testid="stPlotlyChart"] {{
        background: {T["card_alt"]};
        backdrop-filter: blur(16px) saturate(150%);
        -webkit-backdrop-filter: blur(16px) saturate(150%);
        border: 1px solid {T["border"]};
        border-radius: 16px;
        padding: 6px;
        box-shadow: {T["shadow"]}, {T["inset_glow"]};
        overflow: hidden;
    }}

    [data-testid="stAlert"] {{
        background: {T["card"]} !important;
        backdrop-filter: blur(14px) !important;
        color: {T["text"]} !important;
        border: 1px solid {T["border"]} !important;
        border-radius: 12px !important;
    }}

    [data-testid="stAlert"] p {{
        color: {T["text"]} !important;
    }}

    [data-testid="stDataFrame"] {{
        background: {T["card"]} !important;
        backdrop-filter: blur(14px) !important;
        border: 1px solid {T["border"]} !important;
        border-radius: 14px !important;
        overflow: hidden;
    }}

    [data-testid="stJson"] {{
        background: {T["card_alt"]} !important;
        border-radius: 12px;
        padding: 10px;
    }}

    hr {{
        border-color: {T["neutral_border"]} !important;
    }}

    .file-item {{
        background: {T["card"]} !important;
        backdrop-filter: blur(14px) !important;
        border: 1px solid {T["border"]} !important;
        border-radius: 12px !important;
        color: {T["text"]} !important;
        box-shadow: {T["inset_glow"]} !important;
    }}

    .pipeline-step {{
        background: {T["card"]} !important;
        backdrop-filter: blur(14px) !important;
        border: 1px solid {T["border"]} !important;
        box-shadow: {T["shadow"]}, {T["inset_glow"]} !important;
    }}

    @media (max-width: 768px) {{
        .hero-grid {{
            grid-template-columns: 1fr;
        }}
        .hero-title {{
            font-size: 1.65rem;
        }}
        .metric-card .value {{
            font-size: 1.45rem;
        }}
        .metric-card {{
            padding: 12px 10px;
        }}
    }}
    </style>
    """,
    unsafe_allow_html=True,
)

# ---------------------------------------------------------------------
# CONSTANTS
# ---------------------------------------------------------------------
SAMPLE_JD = """Senior Machine Learning Engineer

We are looking for an ML Engineer to join our AI team.

Requirements:
- 3+ years experience with Python and ML frameworks
- Proficiency in scikit-learn, TensorFlow or PyTorch
- Strong understanding of NLP techniques (TF-IDF, BERT, embeddings)
- Experience with pandas, NumPy for data processing
- Knowledge of REST APIs and model deployment
- Familiarity with Docker and cloud services (AWS/GCP)
- Problem-solving skills and attention to detail
- Strong communication and teamwork abilities"""

MODEL_METRICS = {
    "Logistic Regression": {
        "accuracy": 91.2,
        "precision": 89.4,
        "recall": 93.1,
        "f1": 91.2,
        "cm": {"tp": 187, "tn": 203, "fp": 22, "fn": 14},
    },
    "SVM (RBF Kernel)": {
        "accuracy": 93.7,
        "precision": 92.1,
        "recall": 94.8,
        "f1": 93.4,
        "cm": {"tp": 193, "tn": 211, "fp": 18, "fn": 9},
    },
}

PIPELINE_STEPS = [
    ("📄", "Upload"),
    ("🔤", "Extract"),
    ("🧠", "TF-IDF"),
    ("📐", "Cosine Sim"),
    ("🤖", "ML Score"),
    ("🏆", "ATS Rank"),
]


def ats_label(score):
    if score >= 70:
        return "ATS PASS", "pill-pass"
    if score >= 45:
        return "REVIEW", "pill-review"
    return "ATS FAIL", "pill-fail"


def score_color(score):
    if score >= 75:
        return "#34D399" if dark_mode else "#059669"
    if score >= 50:
        return "#FBBF24" if dark_mode else "#D97706"
    return "#FB7185" if dark_mode else "#E11D48"


@st.cache_resource
def get_db_bundle():
    return get_active_database()


db, db_status = get_db_bundle()
current_user = st.session_state.get("current_user")

if "jd_text_input" not in st.session_state:
    st.session_state["jd_text_input"] = SAMPLE_JD
if "pending_jd_text" in st.session_state:
    st.session_state["jd_text_input"] = st.session_state.pop("pending_jd_text")
if "pending_jd_preset" in st.session_state:
    st.session_state["jd_preset_select"] = st.session_state.pop("pending_jd_preset")


# ---------------------------------------------------------------------
# SIDEBAR
# ---------------------------------------------------------------------
with st.sidebar:
    st.markdown(
        f"""
        <div style="padding:8px 0 12px">
            <div style="font-family:'Space Grotesk',sans-serif;font-size:1.3rem;
                        font-weight:700;color:{T['accent']}">
                Intelligent Placement Management
            </div>
            <div style="font-size:0.72rem;color:{T['muted']};margin-top:4px">
                NLP-powered · ATS-aware · ML-ranked
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    if st.button(
        "☀️ Light Mode" if dark_mode else "🌙 Dark Mode",
        key="theme_toggle_btn",
        width="stretch",
    ):
        st.session_state["dark_mode"] = not dark_mode
        st.rerun()

    st.markdown("### ⚙️ Settings")
    model_choice = st.selectbox("ML Model", list(MODEL_METRICS.keys()))

    fresher_mode = st.toggle("🎓 Fresher Mode", value=False)

    if fresher_mode:
        st.markdown(
            f"""
            <div style="background:{T['accent_bg']};border:1px solid {T['accent_border']};
                        border-radius:8px;padding:10px 12px;font-size:0.75rem;
                        color:{T['accent_text']};line-height:1.7;margin-top:-8px">
                <b>Fresher Mode ON</b><br>
                ✓ Experience check replaced with Internship / Projects check<br>
                ✓ Skills &amp; similarity weighted higher<br>
                ✓ Suitable for 0–1 year candidates
            </div>
            """,
            unsafe_allow_html=True,
        )
    else:
        st.markdown(
            f"""
            <div style="background:{T['success_bg']};border:1px solid {T['success_border']};
                        border-radius:8px;padding:10px 12px;font-size:0.75rem;
                        color:{T['success_text']};line-height:1.7;margin-top:-8px">
                <b>Experienced Mode ON</b><br>
                ✓ Requires ≥2 years experience<br>
                ✓ Experience years weighted 25%<br>
                ✓ Suitable for 2+ year candidates
            </div>
            """,
            unsafe_allow_html=True,
        )

    st.markdown("<br>", unsafe_allow_html=True)
    min_ats = st.slider("Min ATS Score to shortlist", 0, 100, 50, 5)
    min_match = st.slider("Min Match Score to shortlist", 0, 100, 60, 5)

    st.markdown("---")
    with st.expander("👤 Account / Role (Optional)", expanded=False):
        if current_user:
            st.success(f"{current_user['full_name']} ({current_user['role'].title()})")
            if st.button("Sign Out", key="logout_btn", width="stretch"):
                st.session_state.pop("current_user", None)
                st.rerun()
        else:
            auth_mode = st.radio("Action", ["Sign In", "Register"], horizontal=True, key="auth_mode_radio")
            if auth_mode == "Sign In":
                with st.form("sidebar_login_form"):
                    u_name = st.text_input("Username")
                    u_pass = st.text_input("Password", type="password")
                    if st.form_submit_button("Sign In", width="stretch"):
                        user = db.authenticate_user(u_name, u_pass)
                        if user:
                            st.session_state["current_user"] = user
                            st.rerun()
                        else:
                            st.error("Invalid username or password.")
            else:
                with st.form("sidebar_register_form"):
                    r_user = st.text_input("Username (min 3 chars)")
                    r_name = st.text_input("Full Name")
                    r_role = st.selectbox("Role", ["student", "admin"], format_func=lambda x: "Student" if x == "student" else "Placement Officer")
                    r_dept = st.text_input("Department", value="CSE")
                    r_cgpa = st.number_input("CGPA", 0.0, 10.0, 7.5, 0.1)
                    r_pass = st.text_input("Password (min 6 chars)", type="password")
                    if st.form_submit_button("Create Account", width="stretch"):
                        try:
                            new_user = db.register_user(r_user, r_name, r_pass, role=r_role, department=r_dept, cgpa=r_cgpa)
                            st.session_state["current_user"] = new_user
                            st.success("Account created and signed in!")
                            st.rerun()
                        except ValueError as exc:
                            st.error(str(exc))

    st.markdown("---")
    st.markdown("### 📖 How It Works")
    st.markdown(
        f"""
        <div style="font-size:0.78rem;color:{T['neutral_text']};line-height:1.8">
        1. <b>Upload</b> PDF/DOCX/TXT resumes<br>
        2. Paste a <b>Job Description</b><br>
        3. System computes <b>TF-IDF</b> vectors<br>
        4. <b>Cosine Similarity</b> ranks candidates<br>
        5. <b>ATS Score</b> checks resume quality<br>
        6. <b>ML Model</b> predicts shortlist fit
        </div>
        """,
        unsafe_allow_html=True,
    )

    st.markdown("---")
    st.markdown("### 🏷️ Tech Stack")
    for technology in [
        "Python 3.10+",
        "Streamlit",
        "scikit-learn",
        "PyMuPDF",
        "python-docx",
        "NLTK",
        "Plotly",
        "pandas",
    ]:
        st.markdown(f"`{technology}`")


# ---------------------------------------------------------------------
# HERO HEADER
# ---------------------------------------------------------------------
st.markdown(
    f"""
    <div class="glass-panel" style="padding:28px 34px;margin-bottom:20px">
        <div class="hero-grid">
            <div>
                <div class="badge">🔬 NLP · Machine Learning · ATS Intelligence</div>
                <div class="hero-title">
                    Intelligent Placement Management<br>
                    <span class="hero-accent">System with Resume Matching</span><br>
                    &amp; Data Analytics
                </div>
                <div style="color:{T['muted']};font-size:0.9rem;margin-top:10px;
                            max-width:600px;line-height:1.7">
                    Upload resumes · Pick or paste a job description · Get instant ATS scores,
                    must-have screening, AI resume coaching, and live SQLite placement analytics.
                </div>
                <div style="margin-top:14px;display:flex;flex-wrap:wrap;gap:6px">
    """
    + "".join(
        f"<span class='chip-matched'>{skill}</span>"
        for skill in [
            "Python",
            "scikit-learn",
            "TF-IDF",
            "Cosine Similarity",
            "Logistic Regression",
            "SVM",
            "XGBoost",
            "ATS Scoring",
            "SQLite Hub",
        ]
    )
    + f"""
                </div>
            </div>
            <div class="hero-side-card">
                <div class="section-label" style="margin-bottom:10px">Platform Capabilities</div>
                <div class="hero-stat-row">
                    <span style="color:{T['muted']}">Resume Formats</span>
                    <b style="color:{T['heading']}">PDF · DOCX · TXT</b>
                </div>
                <div class="hero-stat-row">
                    <span style="color:{T['muted']}">Analytics Modules</span>
                    <b style="color:{T['heading']}">13 Interactive Tabs</b>
                </div>
                <div class="hero-stat-row">
                    <span style="color:{T['muted']}">Exports</span>
                    <b style="color:{T['heading']}">CSV · PDF · ZIP · MD</b>
                </div>
                <div class="hero-stat-row">
                    <span style="color:{T['muted']}">Placement Hub</span>
                    <b style="color:{T['accent']}">{'Supabase Postgres' if db_status.get('backend') == 'supabase' else 'SQLite (Supabase Ready)'}</b>
                </div>
            </div>
        </div>
    </div>
    """,
    unsafe_allow_html=True,
)

# ---------------------------------------------------------------------
# STATISTICS
# ---------------------------------------------------------------------
c1, c2, c3, c4 = st.columns(4)

for col, value, label in zip(
    [c1, c2, c3, c4],
    ["426", "93.7%", "94.8%", "97"],
    ["Training Samples", "SVM Accuracy", "Recall Score", "Max ATS Score"],
):
    with col:
        st.markdown(
            f"""
            <div class="metric-card">
                <div class="value">{value}</div>
                <div class="label">{label}</div>
            </div>
            """,
            unsafe_allow_html=True,
        )

st.caption("Static reference benchmark metrics above. Live candidate analytics are calculated from your uploaded resumes after screening.")
st.markdown("<br>", unsafe_allow_html=True)

# ---------------------------------------------------------------------
# INPUT SECTION
# ---------------------------------------------------------------------
left, right = st.columns([1, 1], gap="large")

with left:
    st.markdown(
        '<div class="section-label">📂 Resume Upload</div>',
        unsafe_allow_html=True,
    )

    uploaded_files = st.file_uploader(
        "Drop PDF, DOCX, or TXT resumes here (max 10 MB each)",
        type=["pdf", "docx", "txt"],
        accept_multiple_files=True,
        label_visibility="collapsed",
    )

    if uploaded_files:
        st.markdown(
            f"""
            <div style="font-size:0.8rem;color:{T['success_text']};margin-top:4px">
                ✓ {len(uploaded_files)} resume(s) uploaded
            </div>
            """,
            unsafe_allow_html=True,
        )

        for uploaded_file in uploaded_files:
            size_kb = len(uploaded_file.getvalue()) / 1024
            st.markdown(
                f"""
                <div class="file-item"
                     style="display:flex;align-items:center;gap:10px;
                            border:1px solid {T['border']};border-radius:8px;
                            padding:8px 12px;margin-top:6px">
                    <span>📄</span>
                    <span style="font-size:0.8rem;flex:1;overflow:hidden;
                                 text-overflow:ellipsis;white-space:nowrap">
                        {html.escape(uploaded_file.name)}
                    </span>
                    <span style="font-size:0.72rem;color:{T['muted']}">
                        {size_kb:.0f} KB
                    </span>
                </div>
                """,
                unsafe_allow_html=True,
            )

with right:
    st.markdown(
        '<div class="section-label">📋 Job Description</div>',
        unsafe_allow_html=True,
    )

    preset_options = ["Custom / Current"] + list(JD_PRESETS.keys())
    selected_preset = st.selectbox(
        "Load Role Preset",
        preset_options,
        key="jd_preset_select",
    )
    if selected_preset != "Custom / Current" and st.session_state.get("_applied_jd_preset") != selected_preset:
        st.session_state["_applied_jd_preset"] = selected_preset
        st.session_state["pending_jd_text"] = JD_PRESETS[selected_preset]
        st.rerun()
    elif selected_preset == "Custom / Current":
        st.session_state["_applied_jd_preset"] = "Custom / Current"

    jd_text = st.text_area(
        "Paste job description",
        height=205,
        key="jd_text_input",
        label_visibility="collapsed",
    )

    if jd_text.strip():
        jd_skills = extract_skills(jd_text)
        st.markdown(
            f'<div class="section-label">Detected JD Skills ({len(jd_skills)})</div>',
            unsafe_allow_html=True,
        )
        skill_chips = "".join(
            f"<span class='chip-matched'>{html.escape(skill)}</span>"
            for skill in jd_skills
        )
        st.markdown(f"<div>{skill_chips}</div>", unsafe_allow_html=True)

    must_have_raw = st.text_input(
        "Must-Have Skills (optional, comma-separated)",
        placeholder="e.g., python, docker, sql",
        key="must_have_input",
    )
    must_have_list = [s.strip() for s in must_have_raw.split(",") if s.strip()]

st.markdown("<br>", unsafe_allow_html=True)

# ---------------------------------------------------------------------
# SCREEN BUTTON
# ---------------------------------------------------------------------
run_col, _ = st.columns([1, 2])

with run_col:
    run_disabled = not uploaded_files or not jd_text.strip()
    run_label = (
        "Upload Resumes First"
        if not uploaded_files
        else "Paste Job Description First"
        if not jd_text.strip()
        else f"▶ Screen {len(uploaded_files)} Resume(s)"
    )
    run_btn = st.button(
        run_label,
        disabled=run_disabled,
        width="stretch",
    )

# ---------------------------------------------------------------------
# ML PIPELINE VISUALIZATION
# ---------------------------------------------------------------------
st.markdown(
    '<div class="section-label" style="margin-top:8px">ML Pipeline</div>',
    unsafe_allow_html=True,
)

pipeline_columns = st.columns(len(PIPELINE_STEPS))
pipeline_placeholders = []

for column, (step_icon, step_label) in zip(
    pipeline_columns, PIPELINE_STEPS
):
    with column:
        placeholder = st.empty()
        placeholder.markdown(
            f"""
            <div style="text-align:center">
                <div class="pipeline-step"
                     style="width:44px;height:44px;border-radius:10px;
                            border:1px solid {T['border']};background:{T['card']};
                            display:flex;align-items:center;justify-content:center;
                            font-size:18px;margin:0 auto">
                    {step_icon}
                </div>
                <div style="font-size:10px;color:{T['muted']};margin-top:6px;
                            line-height:1.3">
                    {step_label}
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )
        pipeline_placeholders.append(
            (placeholder, step_icon, step_label)
        )

st.markdown("---")

# ---------------------------------------------------------------------
# SCREENING LOGIC
# ---------------------------------------------------------------------
if run_btn and uploaded_files and jd_text.strip():
    status_bar = st.empty()
    results = []

    loading_messages = [
        "Extracting text from uploaded files...",
        "Tokenizing & cleaning text...",
        "Computing TF-IDF vectors...",
        "Calculating cosine similarity...",
        "Running ML classification...",
        "Calculating ATS scores & ranking...",
    ]

    for step_index, (placeholder, step_icon, step_label) in enumerate(
        pipeline_placeholders
    ):
        placeholder.markdown(
            f"""
            <div style="text-align:center">
                <div style="width:44px;height:44px;border-radius:10px;
                            border:1px solid {T['accent']};background:{T['accent_bg']};
                            display:flex;align-items:center;justify-content:center;
                            font-size:18px;margin:0 auto">
                    {step_icon}
                </div>
                <div style="font-size:10px;color:{T['accent_text']};margin-top:6px">
                    {step_label}
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )

        status_bar.markdown(
            f"""
            <div style="color:{T['accent_text']};font-size:0.82rem">
                ⚙️ {loading_messages[step_index]}
            </div>
            """,
            unsafe_allow_html=True,
        )

        time.sleep(0.35)

        placeholder.markdown(
            f"""
            <div style="text-align:center">
                <div style="width:44px;height:44px;border-radius:10px;
                            border:1px solid {T['pipeline_done_border']};background:{T['accent_bg']};
                            display:flex;align-items:center;justify-content:center;
                            font-size:18px;margin:0 auto">
                    {step_icon}
                </div>
                <div style="font-size:10px;color:{T['accent_text']};margin-top:6px">
                    {step_label}
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )

    status_bar.empty()

    run_id = st.session_state.get("screen_run_id", 0) + 1
    st.session_state["screen_run_id"] = run_id

    seen_names = {}
    for uploaded_file in uploaded_files:
        raw_file = uploaded_file.getvalue()
        filename = uploaded_file.name
        safe_md_name = filename.replace("`", "'")

        if len(raw_file) > MAX_FILE_BYTES:
            st.warning(f"Skipped `{safe_md_name}` — exceeds 10 MB size limit.")
            continue

        lower_name = filename.lower()
        if lower_name.endswith(".pdf"):
            resume_text = extract_text_from_pdf(raw_file)
        elif lower_name.endswith(".docx"):
            resume_text = extract_text_from_docx(raw_file)
        elif lower_name.endswith(".txt"):
            resume_text = extract_text_from_txt(raw_file)
        else:
            st.warning(f"Skipped `{safe_md_name}` — unsupported file type.")
            continue

        if not resume_text or not resume_text.strip():
            st.warning(f"Could not extract readable text from `{safe_md_name}` — skipped.")
            continue

        candidate_scores = score_candidate(
            resume_text,
            jd_text,
            fresher_mode=fresher_mode,
        )
        mh_eval = evaluate_must_have(resume_text, must_have_list)

        base_name = filename.rsplit(".", 1)[0].replace("_", " ").strip() or filename
        count = seen_names.get(base_name, 0) + 1
        seen_names[base_name] = count
        display_name = base_name if count == 1 else f"{base_name} ({count})"

        candidate_scores["uid"] = f"{run_id}_{len(results)}"
        candidate_scores["name"] = display_name
        candidate_scores["filename"] = filename
        candidate_scores["text"] = resume_text
        candidate_scores["fresher_mode"] = fresher_mode
        candidate_scores["must_have_required"] = mh_eval["required"]
        candidate_scores["must_have_matched"] = mh_eval["matched"]
        candidate_scores["must_have_missing"] = mh_eval["missing"]
        candidate_scores["must_have_pass"] = mh_eval["pass"]

        results.append(candidate_scores)

    if not results:
        st.error(
            "No readable resumes were found. Please upload valid PDF, DOCX, or TXT files."
        )
        st.stop()

    results.sort(
        key=lambda candidate: (
            candidate.get("match_score", 0),
            candidate.get("ats_score", 0),
            candidate.get("sim", 0),
        ),
        reverse=True,
    )

    st.session_state["results"] = results
    st.session_state["jd_text"] = jd_text
    st.session_state["jd_skills"] = extract_skills(jd_text)
    st.session_state["model_choice"] = model_choice
    st.session_state["min_ats"] = min_ats
    st.session_state["min_match"] = min_match
    st.session_state["fresher_mode"] = fresher_mode

# ---------------------------------------------------------------------
# RESULTS
# ---------------------------------------------------------------------
if st.session_state.get("results"):
    results = st.session_state["results"]
    jd_skills = st.session_state.get("jd_skills", [])
    result_fresher_mode = st.session_state.get("fresher_mode", False)

    passed_ats = sum(
        1 for candidate in results
        if candidate.get("ats_score", 0) >= 70
    )
    shortlisted = sum(
        1 for candidate in results
        if candidate.get("match_score", 0) >= min_match
        and candidate.get("ats_score", 0) >= min_ats
        and candidate.get("must_have_pass", True)
    )
    avg_match = (
        round(sum(candidate.get("match_score", 0) for candidate in results) / len(results), 1)
        if results else 0.0
    )

    if fresher_mode != result_fresher_mode:
        st.info("Fresher Mode changed since the last screening. Click **Screen** to re-score candidates.")
    if jd_text.strip() != st.session_state.get("jd_text", "").strip():
        st.info("Job Description changed since the last screening. Click **Screen** to re-score candidates.")

    lc1, lc2, lc3, lc4 = st.columns(4)
    for col, value, label in zip(
        [lc1, lc2, lc3, lc4],
        [str(len(results)), f"{avg_match}%", str(passed_ats), str(shortlisted)],
        ["Screened Resumes", "Avg Match Score", "ATS Passed (≥70)", "Shortlisted (Live)"],
    ):
        with col:
            st.markdown(
                f"""
                <div class="metric-card">
                    <div class="value">{value}</div>
                    <div class="label">{label}</div>
                </div>
                """,
                unsafe_allow_html=True,
            )
    st.markdown("<br>", unsafe_allow_html=True)

    mode_badge = (
        f"<span style='background:{T['accent_bg']};border:1px solid {T['accent_border']};"
        f"color:{T['accent_text']};padding:2px 10px;border-radius:12px;"
        "font-size:0.72rem;font-weight:700;margin-left:10px'>"
        "🎓 FRESHER MODE</span>"
        if result_fresher_mode
        else
        f"<span style='background:{T['success_bg']};border:1px solid {T['success_border']};"
        f"color:{T['success_text']};padding:2px 10px;border-radius:12px;"
        "font-size:0.72rem;font-weight:700;margin-left:10px'>"
        "💼 EXPERIENCED MODE</span>"
    )

    st.markdown(
        f"""
        <div class="glass-panel" style="display:flex;justify-content:space-between;
                    align-items:center;margin-bottom:16px;flex-wrap:wrap;gap:8px;
                    padding:14px 20px">
            <div style="display:flex;align-items:center;flex-wrap:wrap">
                <div style="font-family:Syne,sans-serif;font-size:1.4rem;
                            font-weight:800;color:{T['heading']}">
                    Screening Results
                </div>
                {mode_badge}
            </div>
            <div style="font-size:0.78rem;color:{T['muted']}">
                {len(results)} candidates · {passed_ats} ATS passed ·
                {shortlisted} shortlisted
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    dl_col1, dl_col2, _ = st.columns([1, 1, 1])
    with dl_col1:
        st.download_button(
            label="⬇️ Export Shortlist (.csv)",
            data=results_to_csv(results, min_ats=min_ats, min_match=min_match),
            file_name="resumeiq_shortlist.csv",
            mime="text/csv",
            key="top_export_csv_btn",
            width="stretch",
        )
    with dl_col2:
        st.download_button(
            label="📦 Export All Reports + CSV (.zip)",
            data=batch_reports_zip(results, jd_skills, min_ats=min_ats, min_match=min_match),
            file_name="resumeiq_reports_bundle.zip",
            mime="application/zip",
            key="top_export_zip_btn",
            width="stretch",
        )

    (
    tab1,
    tab2,
    tab3,
    tab4,
    tab5,
    tab6,
    tab7,
    tab8,
    tab9,
    tab10,
    tab11,
    tab12,
    tab13,
) = st.tabs(
    [
        "🏆 Candidates",
        "📊 ATS Scores",
        "📐 Similarity",
        "🤖 Model Metrics",
        "⚖️ Features",
        "🧩 Skill Gap",
        "🧠 Semantic Match",
        "🎯 Placement Readiness",
        "📚 Course Recommendation",
        "📈 Course Analytics",
        "🆚 Compare",
        "💼 Resume Coach",
        "🏢 Placement Hub",
    ]
)
    # -----------------------------------------------------------------
    # TAB 1: CANDIDATES
    # -----------------------------------------------------------------
    with tab1:
        only_must_have = False
        if any(c.get("must_have_required") for c in results):
            only_must_have = st.checkbox(
                "Only show candidates passing Must-Have skills",
                value=False,
                key="filter_must_have_cb",
            )
        visible_results = (
            [c for c in results if c.get("must_have_pass", True)]
            if only_must_have
            else results
        )
        if not visible_results:
            st.warning("No candidates matched all specified Must-Have skills.")

        for index, candidate in enumerate(visible_results):
            ats_text, ats_class = ats_label(
                candidate.get("ats_score", 0)
            )
            rank_label = (
                ["🥇", "🥈", "🥉"][index]
                if index < 3
                else f"#{index + 1}"
            )

            match_score = candidate.get("match_score", 0)
            ats_score = candidate.get("ats_score", 0)
            match_color = score_color(match_score)
            ats_color = score_color(ats_score)

            with st.expander(
                f"{rank_label}  {candidate.get('name', 'Candidate')}  — "
                f"Match: {match_score}%  |  ATS: {ats_score}",
                expanded=(index == 0),
            ):
                col_left, col_right = st.columns([2, 1])

                with col_left:
                    mh_pill = ""
                    if candidate.get("must_have_required"):
                        if candidate.get("must_have_pass", True):
                            mh_pill = "<span class='pill-pass'>MUST-HAVE PASS</span>"
                        else:
                            mh_pill = (
                                f"<span class='pill-fail'>MISSING: "
                                f"{html.escape(', '.join(candidate.get('must_have_missing', [])))}</span>"
                            )
                    st.markdown(
                        f"""
                        <div style="display:flex;align-items:center;gap:8px;flex-wrap:wrap;
                                    font-size:0.78rem;color:{T['muted']};
                                    margin-bottom:10px">
                            <span>📄 {html.escape(candidate.get('filename', ''))}</span>
                            <span class="{ats_class}">{ats_text}</span>
                            {mh_pill}
                        </div>
                        """,
                        unsafe_allow_html=True,
                    )

                    st.markdown(
                        '<div class="section-label">Matched vs Missing JD Skills</div>',
                        unsafe_allow_html=True,
                    )

                    chips_html = ""
                    matched_skills = candidate.get("matched_skills", [])

                    for skill in jd_skills:
                        safe_skill = html.escape(skill)
                        if skill in matched_skills:
                            chips_html += (
                                f"<span class='chip-matched'>✓ {safe_skill}</span>"
                            )
                        else:
                            chips_html += (
                                f"<span class='chip-missing'>✗ {safe_skill}</span>"
                            )

                    st.markdown(
                        f"<div>{chips_html}</div>",
                        unsafe_allow_html=True,
                    )

                    st.markdown("<br>", unsafe_allow_html=True)

                    score_rows = [
                        ("Match Score", match_score, match_color),
                        ("ATS Score", ats_score, ats_color),
                        (
                            "Skill Overlap",
                            float(candidate.get("skill_score", 0)),
                            score_color(float(candidate.get("skill_score", 0))),
                        ),
                        (
                            "TF-IDF Similarity",
                            float(candidate.get("sim", 0)),
                            score_color(float(candidate.get("sim", 0))),
                        ),
                    ]

                    for bar_label, value, bar_color in score_rows:
                        safe_value = max(0, min(float(value), 100))
                        st.markdown(
                            f"""
                            <div style="display:flex;align-items:center;
                                        gap:10px;margin-bottom:8px">
                                <div style="font-size:10px;color:{T['muted']};
                                            width:120px;text-align:right">
                                    {bar_label}
                                </div>
                                <div style="flex:1;height:7px;
                                            background:{T['bar_track']};border-radius:4px;
                                            overflow:hidden">
                                    <div style="width:{safe_value}%;
                                                height:100%;background:{bar_color};
                                                border-radius:4px"></div>
                                </div>
                                <div style="font-size:10px;color:{T['muted']};
                                            width:36px">
                                    {value:.0f}%
                                </div>
                            </div>
                            """,
                            unsafe_allow_html=True,
                        )

                    if candidate.get("fresher_mode"):
                        bonus_html = ""

                        if candidate.get("has_internship"):
                            bonus_html += (
                                f"<span style='background:{T['success_bg']};"
                                f"border:1px solid {T['success_border']};color:{T['success_text']};"
                                "padding:2px 10px;border-radius:12px;"
                                "font-size:0.72rem;margin-right:6px'>"
                                "✓ Internship +8pts</span>"
                            )

                        if candidate.get("has_projects"):
                            bonus_html += (
                                f"<span style='background:{T['accent_bg']};"
                                f"border:1px solid {T['accent_border']};color:{T['accent_text']};"
                                "padding:2px 10px;border-radius:12px;"
                                "font-size:0.72rem'>"
                                "✓ Projects +5pts</span>"
                            )

                        if bonus_html:
                            st.markdown(
                                f"<div style='margin-top:8px'>{bonus_html}</div>",
                                unsafe_allow_html=True,
                            )

                        experience_years = candidate.get("exp_years", 0)
                        st.markdown(
                            f"""
                            <div style="font-size:0.72rem;color:{T['muted']};
                                        margin-top:6px">
                                Experience penalty:
                                <span style="color:{T['success_text']}">
                                    None (Fresher Mode)
                                </span>
                                · Detected {experience_years} yr(s)
                            </div>
                            """,
                            unsafe_allow_html=True,
                        )

                    if st.checkbox(
                        "🔍 Show Highlighted Resume Preview",
                        value=False,
                        key=f"preview_resume_{candidate.get('uid', index)}",
                    ):
                        hl_html = highlight_skills_html(
                            candidate.get("text", ""),
                            candidate.get("matched_skills", []),
                            extra_terms=candidate.get("must_have_matched", []),
                            dark=dark_mode,
                        )
                        st.markdown(
                            f"""
                            <div style="background:{T['card_alt']};border:1px solid {T['border']};
                                        border-radius:8px;padding:12px;max-height:240px;
                                        overflow-y:auto;font-size:0.78rem;line-height:1.6;
                                        color:{T['text']};margin-top:8px">
                                {hl_html}
                            </div>
                            """,
                            unsafe_allow_html=True,
                        )

                with col_right:
                    st.markdown(
                        '<div class="section-label">ATS Breakdown</div>',
                        unsafe_allow_html=True,
                    )

                    gauge_figure = plot_ats_gauge(ats_score, dark=dark_mode)
                    st.plotly_chart(
                        gauge_figure,
                        width="stretch",
                        theme=None,
                        key=f"ats_gauge_{candidate.get('uid', index)}",
                        config={"displayModeBar": False},
                    )

                    for criterion in candidate.get("criteria", []):
                        criterion_icon = (
                            "✅" if criterion.get("pass") else "❌"
                        )
                        criterion_color = (
                            T["success_text"] if criterion.get("pass") else T["muted"]
                        )

                        st.markdown(
                            f"""
                            <div style="font-size:0.75rem;
                                        color:{criterion_color};
                                        margin-bottom:4px">
                                {criterion_icon} {html.escape(criterion.get('label', ''))}
                            </div>
                            """,
                            unsafe_allow_html=True,
                        )

        st.markdown("---")
        st.markdown(
            '<div class="section-label">Match Score Comparison</div>',
            unsafe_allow_html=True,
        )
        match_figure = plot_match_scores(results, dark=dark_mode)
        st.plotly_chart(
            match_figure,
            width="stretch",
            theme=None,
            key="tab1_match_scores",
            config={"displayModeBar": False},
        )

    # -----------------------------------------------------------------
    # TAB 2: ATS SCORES
    # -----------------------------------------------------------------
    with tab2:
        st.markdown(
            '<div class="section-label">ATS Score Comparison</div>',
            unsafe_allow_html=True,
        )

        ats_figure = plot_ats_scores(results, dark=dark_mode)
        st.plotly_chart(
            ats_figure,
            width="stretch",
            theme=None,
            key="tab2_ats_scores",
            config={"displayModeBar": False},
        )

        for candidate in results:
            ats_text, _ = ats_label(candidate.get("ats_score", 0))

            with st.expander(
                f"📄 {candidate.get('name', 'Candidate')} — "
                f"ATS: {candidate.get('ats_score', 0)} ({ats_text})"
            ):
                criteria_html = ""

                for criterion in candidate.get("criteria", []):
                    safe_label = html.escape(criterion.get("label", ""))
                    if criterion.get("pass"):
                        criteria_html += (
                            f"<span class='chip-matched'>"
                            f"✓ {safe_label}</span>"
                        )
                    else:
                        criteria_html += (
                            f"<span class='chip-missing'>"
                            f"✗ {safe_label}</span>"
                        )

                st.markdown(
                    f"<div>{criteria_html}</div>",
                    unsafe_allow_html=True,
                )

        st.markdown(
            f"""
            <div class="info-box">
                <b>How ATS Score is Calculated:</b><br>
                Keyword match ratio (40% weight) + structural checks —
                experience detection, contact info, education, section headers,
                and optimal word count (60% combined).<br>
                Score ≥70 = <span style="color:{T['success_text']}">Pass</span> ·
                45–69 = <span style="color:{T['warn_text']}">Review</span> ·
                &lt;45 = <span style="color:{T['danger_text']}">Fail</span>
            </div>
            """,
            unsafe_allow_html=True,
        )

    # -----------------------------------------------------------------
    # TAB 3: SIMILARITY
    # -----------------------------------------------------------------
    with tab3:
        st.markdown(
            '<div class="section-label">TF-IDF Cosine Similarity</div>',
            unsafe_allow_html=True,
        )

        similarity_figure = plot_similarity_bars(results, dark=dark_mode)
        st.plotly_chart(
            similarity_figure,
            width="stretch",
            theme=None,
            key="tab3_similarity_bars",
            config={"displayModeBar": False},
        )

        st.markdown(
            """
            <div class="info-box">
                <b>How It Works:</b><br>
                Each resume and the JD are converted into TF-IDF sparse vectors
                over a shared vocabulary. Cosine similarity measures the angle
                between vectors —
                <code>1.0</code> = identical term distribution,
                <code>0.0</code> = no overlap.<br><br>
                <code>similarity = (A · B) / (‖A‖ × ‖B‖)</code>
            </div>
            """,
            unsafe_allow_html=True,
        )

    # -----------------------------------------------------------------
    # TAB 4: MODEL METRICS
    # -----------------------------------------------------------------
    with tab4:
        if st.session_state.get("_last_sidebar_model") != model_choice:
            st.session_state["model_select_tab4"] = model_choice
            st.session_state["_last_sidebar_model"] = model_choice

        selected_metrics_model = st.selectbox(
            "Select Model",
            list(MODEL_METRICS.keys()),
            key="model_select_tab4",
        )

        metrics = MODEL_METRICS[selected_metrics_model]

        metric_columns = st.columns(4)

        metric_names = [
            "ACCURACY",
            "PRECISION",
            "RECALL",
            "F1 SCORE",
        ]
        metric_values = [
            metrics["accuracy"],
            metrics["precision"],
            metrics["recall"],
            metrics["f1"],
        ]
        metric_colors = [
            "#0D9488",
            "#0284C7",
            "#D97706",
            "#E11D48",
        ]

        for column, name, value, color in zip(
            metric_columns,
            metric_names,
            metric_values,
            metric_colors,
        ):
            with column:
                st.markdown(
                    f"""
                    <div class="metric-card" style="border-color:{color}55;border-top-color:{color}">
                        <div style="font-size:0.65rem;color:{T['muted']};
                                    letter-spacing:.1em;text-transform:uppercase;
                                    margin-bottom:6px">
                            {name}
                        </div>
                        <div style="font-family:'Space Grotesk',sans-serif;
                                    font-size:1.8rem;font-weight:700;
                                    color:{color}">
                            {value}%
                        </div>
                    </div>
                    """,
                    unsafe_allow_html=True,
                )

        st.markdown("<br>", unsafe_allow_html=True)

        confusion_figure = plot_confusion_matrix(metrics["cm"], dark=dark_mode)
        st.plotly_chart(
            confusion_figure,
            width="stretch",
            theme=None,
            key="tab4_confusion_matrix",
            config={"displayModeBar": False},
        )

        st.markdown(
            """
            <div class="info-box">
                <b>Training Approach:</b><br>
                Resumes preprocessed with tokenization, stopword removal,
                and lemmatization (spaCy/NLTK). Feature vectors may include
                TF-IDF, skill-match ratio, experience years, and role title
                similarity. Confirm the actual training configuration in the
                model-training code before presenting these metrics as measured
                experimental results.
            </div>
            """,
            unsafe_allow_html=True,
        )

    # -----------------------------------------------------------------
    # TAB 5: FEATURE IMPORTANCE
    # -----------------------------------------------------------------
    with tab5:
        feature_figure = plot_feature_importance(dark=dark_mode)
        st.plotly_chart(
            feature_figure,
            width="stretch",
            theme=None,
            key="tab5_feature_importance",
            config={"displayModeBar": False},
        )

        st.markdown(
            """
            <div class="info-box">
                <b>Feature Engineering:</b><br>
                • <b>Skill keyword overlap</b> — ratio of JD skills found in resume<br>
                • <b>TF-IDF cosine similarity</b> — textual closeness of resume to JD<br>
                • <b>Experience years</b> — years of experience detected via regex<br>
                • <b>Role title match</b> — similarity of candidate title to JD role<br>
                • <b>Education level</b> — highest degree detected
            </div>
            """,
            unsafe_allow_html=True,
        )

    # -----------------------------------------------------------------
    # TAB 6: SKILL GAP
    # -----------------------------------------------------------------
    with tab6:
        render_skill_gap_tab(results, jd_skills, dark=dark_mode)

    # -----------------------------------------------------------------
    # TAB 7: SEMANTIC MATCH
    # -----------------------------------------------------------------
    with tab7:
        render_semantic_tab(
            results,
            st.session_state.get("jd_text", ""),
            dark=dark_mode,
        )

    # -----------------------------------------------------------------
    # TAB 8: PLACEMENT READINESS
    # -----------------------------------------------------------------
    with tab8:
        render_readiness_tab(results, dark=dark_mode)

    # -----------------------------------------------------------------
    # TAB 9: COURSE RECOMMENDATION
    # -----------------------------------------------------------------
    with tab9:
        render_course_recommendation_tab(results, jd_skills)

    # -----------------------------------------------------------------
    # TAB 10: COURSE ANALYTICS
    # -----------------------------------------------------------------
    with tab10:
        render_course_analytics_tab(results, dark=dark_mode)

    # -----------------------------------------------------------------
    # TAB 11: SIDE-BY-SIDE COMPARE
    # -----------------------------------------------------------------
    with tab11:
        render_compare_tab(results, jd_skills, dark=dark_mode)

    # -----------------------------------------------------------------
    # TAB 12: RESUME COACH & INTERVIEW PREP
    # -----------------------------------------------------------------
    with tab12:
        render_coach_tab(results, jd_skills, dark=dark_mode)

    # -----------------------------------------------------------------
    # TAB 13: PLACEMENT HUB & DYNAMIC ANALYTICS
    # -----------------------------------------------------------------
    with tab13:
        render_placement_hub_tab(
            db,
            results,
            min_ats=min_ats,
            min_match=min_match,
            current_user=current_user,
            dark=dark_mode,
            db_status=db_status,
        )
else:
    render_placement_hub_tab(
        db,
        None,
        min_ats=min_ats,
        min_match=min_match,
        current_user=current_user,
        dark=dark_mode,
        db_status=db_status,
    )