"""Course recommendation for missing skills.

COURSES is a small curated list. Replace the placeholder search links with real course URLs
for your final submission.
"""
from __future__ import annotations

from urllib.parse import quote_plus

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

COURSES = [
    {"title": "Python for Everybody", "provider": "Coursera", "skills": ["python", "programming"]},
    {"title": "SQL for Data Analysis", "provider": "Coursera", "skills": ["sql", "database", "mysql", "postgresql"]},
    {"title": "Docker for Beginners", "provider": "YouTube", "skills": ["docker", "containers", "devops"]},
    {"title": "Git and GitHub Crash Course", "provider": "YouTube", "skills": ["git", "github", "version control"]},
    {"title": "REST APIs with Flask", "provider": "YouTube", "skills": ["flask", "rest api", "rest apis", "api", "backend"]},
    {"title": "FastAPI Full Course", "provider": "YouTube", "skills": ["fastapi", "rest api", "rest apis", "backend"]},
    {"title": "React Complete Guide", "provider": "Udemy", "skills": ["react", "javascript", "frontend"]},
    {"title": "HTML and CSS Full Course", "provider": "freeCodeCamp", "skills": ["html", "css", "frontend"]},
    {"title": "JavaScript Algorithms and Data Structures", "provider": "freeCodeCamp", "skills": ["javascript", "dsa"]},
    {"title": "Pandas and NumPy for Data Analysis", "provider": "Coursera", "skills": ["pandas", "numpy", "data analysis"]},
    {"title": "Statistics for Data Science", "provider": "Coursera", "skills": ["statistics", "probability"]},
    {"title": "Power BI Beginner to Pro", "provider": "YouTube", "skills": ["power bi", "dashboards", "data visualization"]},
    {"title": "Machine Learning Specialization", "provider": "Coursera", "skills": ["machine learning", "scikit-learn", "xgboost", "tensorflow", "pytorch"]},
    {"title": "TensorFlow & PyTorch Deep Learning", "provider": "Coursera", "skills": ["deep learning", "tensorflow", "pytorch", "keras"]},
    {"title": "NLP with Transformers", "provider": "Coursera", "skills": ["nlp", "bert", "transformers", "tf-idf", "embeddings"]},
    {"title": "AWS Cloud Practitioner", "provider": "Coursera", "skills": ["aws", "cloud"]},
    {"title": "Google Cloud Fundamentals", "provider": "Coursera", "skills": ["gcp", "cloud"]},
    {"title": "Data Structures and Algorithms", "provider": "Udemy", "skills": ["dsa", "algorithms", "problem solving", "problem-solving"]},
    {"title": "C++ and C# Programming Essentials", "provider": "YouTube", "skills": ["c++", "c#", "programming"]},
    {"title": "Communication, Teamwork & Critical Thinking", "provider": "Coursera", "skills": ["communication", "teamwork", "attention to detail", "leadership"]},
]

_SEARCH = {
    "Coursera": "https://www.coursera.org/search?query=",
    "YouTube": "https://www.youtube.com/results?search_query=",
    "Udemy": "https://www.udemy.com/courses/search/?q=",
    "freeCodeCamp": "https://www.freecodecamp.org/news/search?query=",
}


def _link(course: dict) -> str:
    return _SEARCH.get(course["provider"], _SEARCH["YouTube"]) + quote_plus(course["title"])


def recommend(missing_skills: list[str], per_skill: int = 2) -> dict[str, list[dict]]:
    """{missing skill: [course, ...]}. Exact tag match first, TF-IDF similarity as fallback."""
    if not missing_skills:
        return {}
    docs = [c["title"] + " " + " ".join(c["skills"]) for c in COURSES]
    tfidf = TfidfVectorizer(
        stop_words="english",
        token_pattern=r"(?u)\b\w[\w+#.-]*\b",
    ).fit(docs)
    doc_vecs = tfidf.transform(docs)

    result: dict[str, list[dict]] = {}
    for skill in missing_skills:
        key = skill.strip().lower()
        key_norm = key.replace("-", " ")
        hits = [
            c for c in COURSES
            if key in c["skills"] or key_norm in {s.replace("-", " ") for s in c["skills"]}
        ]
        if not hits and key:
            try:
                sims = cosine_similarity(tfidf.transform([key]), doc_vecs)[0]
                ranked = sims.argsort()[::-1][:per_skill]
                hits = [COURSES[i] for i in ranked if sims[i] > 0]
            except ValueError:
                hits = []
        result[skill] = [{**c, "link": _link(c)} for c in hits[:per_skill]]
    return result
