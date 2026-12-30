
import plotly.graph_objects as go
import streamlit as st
from collections import Counter
from urllib.parse import quote_plus
from utils.visualizer import get_theme, layout_base


# ---------------------------------------------------------
# COURSE DATABASE
# ---------------------------------------------------------

COURSE_CATALOG = {
    "python": {
        "title": "Python for Everybody",
        "platform": "Coursera",
        "url": "https://www.coursera.org/search?query=Python+for+Everybody",
        "category": "Programming"
    },
    "machine learning": {
        "title": "Machine Learning Specialization",
        "platform": "Coursera",
        "url": "https://www.coursera.org/search?query=Machine+Learning+Specialization",
        "category": "Machine Learning"
    },
    "scikit-learn": {
        "title": "Scikit-learn Tutorials",
        "platform": "YouTube",
        "url": "https://www.youtube.com/results?search_query=Scikit+Learn+Tutorial",
        "category": "Machine Learning"
    },
    "tensorflow": {
        "title": "TensorFlow Developer Tutorials",
        "platform": "YouTube",
        "url": "https://www.youtube.com/results?search_query=TensorFlow+Tutorial",
        "category": "Machine Learning"
    },
    "pytorch": {
        "title": "PyTorch Fundamentals",
        "platform": "YouTube",
        "url": "https://www.youtube.com/results?search_query=PyTorch+Tutorial",
        "category": "Machine Learning"
    },
    "nlp": {
        "title": "Natural Language Processing",
        "platform": "Coursera",
        "url": "https://www.coursera.org/search?query=Natural+Language+Processing",
        "category": "NLP"
    },
    "bert": {
        "title": "NLP with Transformers",
        "platform": "Coursera",
        "url": "https://www.coursera.org/search?query=NLP+with+Transformers",
        "category": "NLP"
    },
    "tf-idf": {
        "title": "TF-IDF and Text Mining",
        "platform": "YouTube",
        "url": "https://www.youtube.com/results?search_query=TF+IDF+Text+Mining",
        "category": "NLP"
    },
    "embeddings": {
        "title": "Word Embeddings Explained",
        "platform": "YouTube",
        "url": "https://www.youtube.com/results?search_query=Word+Embeddings+Tutorial",
        "category": "NLP"
    },
    "pandas": {
        "title": "Pandas for Data Analysis",
        "platform": "Coursera",
        "url": "https://www.coursera.org/search?query=Pandas+Data+Analysis",
        "category": "Data Science"
    },
    "numpy": {
        "title": "NumPy Fundamentals",
        "platform": "YouTube",
        "url": "https://www.youtube.com/results?search_query=NumPy+Tutorial",
        "category": "Data Science"
    },
    "docker": {
        "title": "Docker for Beginners",
        "platform": "YouTube",
        "url": "https://www.youtube.com/results?search_query=Docker+for+Beginners",
        "category": "Deployment"
    },
    "rest api": {
        "title": "REST APIs with FastAPI",
        "platform": "YouTube",
        "url": "https://www.youtube.com/results?search_query=FastAPI+REST+API+Course",
        "category": "Deployment"
    },
    "aws": {
        "title": "AWS Cloud Practitioner",
        "platform": "Coursera",
        "url": "https://www.coursera.org/search?query=AWS+Cloud+Practitioner",
        "category": "Cloud"
    },
    "gcp": {
        "title": "Google Cloud Fundamentals",
        "platform": "YouTube",
        "url": "https://www.youtube.com/results?search_query=Google+Cloud+Fundamentals",
        "category": "Cloud"
    },
    "cloud": {
        "title": "Cloud Computing Fundamentals",
        "platform": "Coursera",
        "url": "https://www.coursera.org/search?query=Cloud+Computing",
        "category": "Cloud"
    },
    "attention to detail": {
        "title": "Problem Solving and Critical Thinking",
        "platform": "Coursera",
        "url": "https://www.coursera.org/search?query=Critical+Thinking",
        "category": "Professional Skills"
    },
    "communication": {
        "title": "Effective Communication Skills",
        "platform": "Coursera",
        "url": "https://www.coursera.org/search?query=Communication+Skills",
        "category": "Professional Skills"
    },
    "teamwork": {
        "title": "Teamwork and Collaboration",
        "platform": "Coursera",
        "url": "https://www.coursera.org/search?query=Teamwork",
        "category": "Professional Skills"
    },
    "problem-solving": {
        "title": "Problem Solving Skills",
        "platform": "Coursera",
        "url": "https://www.coursera.org/search?query=Problem+Solving",
        "category": "Professional Skills"
    }
}


# ---------------------------------------------------------
# HELPER FUNCTION
# ---------------------------------------------------------

def get_course(skill):
    skill = skill.lower().strip()

    if skill in COURSE_CATALOG:
        return COURSE_CATALOG[skill]

    return {
        "title": f"{skill.title()} Learning Resources",
        "platform": "YouTube",
        "url": (
            "https://www.youtube.com/results?search_query="
            + quote_plus(f"{skill} Tutorial")
        ),
        "category": "Other Skills"
    }


# ---------------------------------------------------------
# COURSE RECOMMENDATION
# ---------------------------------------------------------

def render_course_recommendation_tab(results, jd_skills):

    st.markdown("## 📚 AI-Based Course Recommendations")

    st.write(
        "Recommended learning resources are generated "
        "from the skills missing in each candidate's resume."
    )

    if not results:
        st.info("Upload resumes and analyze a job description first.")
        return

    candidate_names = [
        candidate.get("name", f"Candidate {i + 1}")
        for i, candidate in enumerate(results)
    ]

    selected_index = st.selectbox(
        "Select Candidate",
        range(len(candidate_names)),
        format_func=lambda i: candidate_names[i],
        key="course_candidate_select"
    )

    candidate = results[selected_index]

    missing_skills = sorted(
        set(candidate.get("missing_skills", []))
    )

    matched_skills = candidate.get("matched_skills", [])

    col1, col2 = st.columns(2)

    with col1:
        st.metric("Matched Skills", len(matched_skills))

    with col2:
        st.metric("Skills to Improve", len(missing_skills))

    st.markdown("---")

    if not missing_skills:
        st.success("No missing JD skills detected for this candidate!")
        return

    st.markdown("### Recommended Learning Courses")

    for skill in missing_skills:

        course = get_course(skill)

        with st.container(border=True):

            st.markdown(f"### 🎯 {skill.title()}")

            st.write(f"**Course:** {course['title']}")

            st.caption(
                f"Category: {course['category']} | "
                f"Platform: {course['platform']}"
            )

            st.markdown(
                f"[Open Learning Resource ↗]({course['url']})"
            )

    st.caption(
        "Course links are learning-resource searches. "
        "Check the provider's page for course details and availability."
    )


# ---------------------------------------------------------
# COURSE ANALYTICS DASHBOARD
# ---------------------------------------------------------

def render_course_analytics_tab(results, dark: bool = False):

    st.markdown("## 📊 Course Analytics Dashboard")

    st.write(
        "This dashboard summarizes learning recommendations "
        "generated from the uploaded candidate resumes."
    )

    if not results:
        st.info("Upload resumes and analyze a job description first.")
        return

    all_missing = []

    for candidate in results:
        all_missing.extend(
            set(candidate.get("missing_skills", []))
        )

    if not all_missing:
        st.success("No missing skills found in the analyzed candidates.")
        return

    skill_counts = Counter(all_missing)

    total_recommendations = sum(skill_counts.values())
    unique_skills = len(skill_counts)
    candidate_count = len(results)

    col1, col2, col3 = st.columns(3)

    col1.metric("Candidates Analyzed", candidate_count)
    col2.metric("Unique Skills to Improve", unique_skills)
    col3.metric("Course Recommendation Count", total_recommendations)

    st.markdown("---")

    t = get_theme(dark)
    lb = layout_base(dark)

    # Most requested skills
    st.markdown("### 📈 Most Recommended Skills")

    top_skills = dict(skill_counts.most_common(10))

    fig_skills = go.Figure(go.Bar(
        x=list(top_skills.keys()),
        y=list(top_skills.values()),
        marker_color=t["accent2"],
    ))
    fig_skills.update_layout(
        **lb,
        height=320,
        xaxis=dict(color=t["muted"]),
        yaxis=dict(color=t["muted"], gridcolor=t["border"]),
    )
    st.plotly_chart(fig_skills, width="stretch", theme=None, key="course_top_skills_chart", config={"displayModeBar": False})

    # Category analysis
    st.markdown("### 📚 Learning Category Analysis")

    category_counts = Counter()

    for skill in all_missing:
        course = get_course(skill)
        category_counts[course["category"]] += 1

    category_data = dict(category_counts.most_common())

    fig_cat = go.Figure(go.Bar(
        x=list(category_data.keys()),
        y=list(category_data.values()),
        marker_color=t["accent"],
    ))
    fig_cat.update_layout(
        **lb,
        height=320,
        xaxis=dict(color=t["muted"]),
        yaxis=dict(color=t["muted"], gridcolor=t["border"]),
    )
    st.plotly_chart(fig_cat, width="stretch", theme=None, key="course_category_chart", config={"displayModeBar": False})

    # Skill summary
    st.markdown("### 📋 Skill Recommendation Summary")

    for skill, count in skill_counts.most_common():

        percentage = (
            count / total_recommendations * 100
            if total_recommendations else 0
        )

        st.write(
            f"**{skill.title()}** — "
            f"{count} recommendation(s) "
            f"({percentage:.1f}%)"
        )

        st.progress(max(0.0, min(percentage / 100.0, 1.0)))

    st.caption(
        "Counts represent generated recommendations, "
        "not actual course enrollments or course completions."
    )
