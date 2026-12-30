
"""
nlp_engine.py — Core NLP logic
- Improved skill extraction with normalization
- Duplicate skill removal
- TF-IDF cosine similarity
- ATS score calculation
- Candidate scoring pipeline
"""

import html
import math
import re


# ---------------------------------------------------------
# SKILL VOCABULARY
# ---------------------------------------------------------

SKILL_ALIASES = {
    # Programming
    "python": ["python"],
    "java": ["java"],
    "javascript": ["javascript", "js"],
    "typescript": ["typescript"],
    "c++": ["c++"],
    "c#": ["c#"],
    "golang": ["golang", "go language"],
    "rust": ["rust"],
    "scala": ["scala"],
    "r programming": ["r programming"],
    "matlab": ["matlab"],
    "sql": ["sql"],
    "bash": ["bash"],
    "shell scripting": ["shell scripting"],

    # Machine Learning
    "machine learning": ["machine learning", "ml"],
    "deep learning": ["deep learning", "dl"],
    "nlp": ["nlp", "natural language processing"],
    "scikit-learn": ["scikit-learn", "sklearn"],
    "tensorflow": ["tensorflow"],
    "pytorch": ["pytorch"],
    "keras": ["keras"],
    "xgboost": ["xgboost"],
    "lightgbm": ["lightgbm"],
    "catboost": ["catboost"],
    "huggingface": ["huggingface"],
    "transformers": ["transformers"],
    "bert": ["bert"],
    "gpt": ["gpt"],
    "llm": ["llm", "large language model"],
    "generative ai": ["generative ai"],

    # NLP
    "tf-idf": ["tf-idf", "tfidf"],
    "word2vec": ["word2vec"],
    "fasttext": ["fasttext"],
    "embeddings": ["embeddings", "word embeddings"],
    "text classification": ["text classification"],
    "named entity recognition": ["named entity recognition", "ner"],
    "sentiment analysis": ["sentiment analysis"],
    "tokenization": ["tokenization"],
    "lemmatization": ["lemmatization"],
    "spacy": ["spacy"],
    "nltk": ["nltk"],
    "gensim": ["gensim"],

    # Data
    "pandas": ["pandas"],
    "numpy": ["numpy"],
    "scipy": ["scipy"],
    "matplotlib": ["matplotlib"],
    "seaborn": ["seaborn"],
    "plotly": ["plotly"],
    "data analysis": ["data analysis"],
    "data science": ["data science"],
    "statistics": ["statistics"],
    "feature engineering": ["feature engineering"],

    # Deployment & Web
    "docker": ["docker"],
    "kubernetes": ["kubernetes"],
    "mlflow": ["mlflow"],
    "airflow": ["airflow"],
    "fastapi": ["fastapi"],
    "flask": ["flask"],
    "django": ["django"],
    "rest api": ["rest api", "rest apis", "rest-api", "restful api", "restful apis", "restful services"],
    "microservices": ["microservices"],
    "react": ["react", "reactjs", "react.js"],
    "node.js": ["node.js", "nodejs"],
    "html": ["html", "html5"],
    "css": ["css", "css3"],
    "tailwind": ["tailwind", "tailwindcss"],

    # Cloud & DevOps
    "aws": ["aws", "amazon web services"],
    "gcp": ["gcp", "google cloud platform", "google cloud"],
    "azure": ["azure", "microsoft azure"],
    "cloud": ["cloud computing", "cloud"],
    "devops": ["devops"],
    "terraform": ["terraform"],
    "s3": ["s3"],
    "ec2": ["ec2"],
    "sagemaker": ["sagemaker"],
    "vertex ai": ["vertex ai"],

    # Data & BI
    "power bi": ["power bi"],
    "tableau": ["tableau"],
    "excel": ["excel", "ms excel", "microsoft excel"],
    "mysql": ["mysql"],
    "dsa": ["dsa", "data structures", "algorithms", "data structures and algorithms"],

    # Tools
    "git": ["git"],
    "github": ["github"],
    "ci/cd": ["ci/cd"],
    "linux": ["linux"],
    "jupyter": ["jupyter"],

    # Soft Skills
    "communication": ["communication", "communication skills"],
    "teamwork": ["teamwork", "team work"],
    "problem-solving": ["problem-solving", "problem solving"],
    "leadership": ["leadership"],
    "attention to detail": ["attention to detail"],

    # Data Engineering
    "spark": ["spark", "apache spark"],
    "kafka": ["kafka", "apache kafka"],
    "hadoop": ["hadoop"],
    "bigquery": ["bigquery"],
    "postgresql": ["postgresql"],
    "mongodb": ["mongodb"],
}


# ---------------------------------------------------------
# TEXT PREPROCESSING
# ---------------------------------------------------------

def preprocess(text: str) -> list:
    """Lowercase, remove punctuation and tokenize."""

    text = text.lower()
    text = re.sub(r"[^a-z0-9\s]", " ", text)

    tokens = text.split()

    return [token for token in tokens if len(token) > 1]


# ---------------------------------------------------------
# SKILL EXTRACTION
# ---------------------------------------------------------

def extract_skills(text: str) -> list:
    """
    Extract unique and normalized skills.

    Example:
    REST, REST API, rest api -> REST API
    TFIDF, TF-IDF -> TF-IDF
    ML, Machine Learning -> Machine Learning
    """

    if not text or not isinstance(text, str):
        return []

    text_lower = text.lower()

    # Normalize punctuation variants
    text_lower = re.sub(r"\btf\s*[- ]?\s*idf\b", "tf-idf", text_lower)
    text_lower = re.sub(r"\bscikit\s+learn\b", "scikit-learn", text_lower)
    text_lower = re.sub(r"\brestful\s+apis?\b", "rest api", text_lower)
    text_lower = re.sub(r"\brest\s*-?\s*apis?\b", "rest api", text_lower)
    text_lower = re.sub(r"\brestful\s+services\b", "rest api", text_lower)
    text_lower = re.sub(r"\bproblem\s+solving\b", "problem-solving", text_lower)

    found = set()

    for canonical_skill, aliases in SKILL_ALIASES.items():

        for alias in sorted(aliases, key=len, reverse=True):

            pattern = r"(?<![a-z0-9])" + re.escape(alias) + r"(?![a-z0-9])"

            if re.search(pattern, text_lower):
                found.add(canonical_skill)
                break

    # Remove duplicate and overlapping broad skills
    if "rest api" in found:
        found.discard("api")
        found.discard("rest")

    return sorted(found)


# ---------------------------------------------------------
# SKILL MATCHING
# ---------------------------------------------------------

def compare_skills(resume_text: str, jd_text: str) -> dict:
    """Compare normalized resume skills with JD skills."""

    resume_skills = extract_skills(resume_text)
    jd_skills = extract_skills(jd_text)

    matched = sorted(set(resume_skills) & set(jd_skills))
    missing = sorted(set(jd_skills) - set(resume_skills))

    percentage = (
        len(matched) / len(jd_skills) * 100
        if jd_skills else 0
    )

    return {
        "resume_skills": resume_skills,
        "jd_skills": jd_skills,
        "matched_skills": matched,
        "missing_skills": missing,
        "skill_score": round(percentage, 1),
        "skill_gap": round(100 - percentage, 1) if jd_skills else 0,
    }


# ---------------------------------------------------------
# TF-IDF COSINE SIMILARITY
# ---------------------------------------------------------

def tfidf_cosine_similarity(doc_a: str, doc_b: str) -> float:
    """
    Compute TF-IDF cosine similarity.
    Uses scikit-learn when available.
    """

    if not doc_a or not doc_b or not doc_a.strip() or not doc_b.strip():
        return 0.0

    try:
        from sklearn.feature_extraction.text import TfidfVectorizer
        from sklearn.metrics.pairwise import cosine_similarity

        vect = TfidfVectorizer(
            stop_words="english",
            max_features=5000,
            token_pattern=r"(?u)(?:[a-zA-Z0-9]+\+\+|[a-zA-Z0-9]+#|\b\w+(?:[/-]\w+)*\b)",
        )

        tfidf = vect.fit_transform([doc_a, doc_b])

        score = cosine_similarity(
            tfidf[0:1],
            tfidf[1:2]
        )[0][0]

        return float(score)

    except ValueError:
        return 0.0
    except ImportError:
        pass

    tokens_a = preprocess(doc_a)
    tokens_b = preprocess(doc_b)

    vocab = list(set(tokens_a + tokens_b))

    def tf(tokens, word):
        return tokens.count(word) / len(tokens) if tokens else 0

    def idf(word):
        df = sum(
            1 for tokens in [tokens_a, tokens_b]
            if word in tokens
        )

        return math.log(3 / (df + 1)) + 1

    def tfidf_vec(tokens):
        return [tf(tokens, word) * idf(word) for word in vocab]

    vec_a = tfidf_vec(tokens_a)
    vec_b = tfidf_vec(tokens_b)

    dot = sum(a * b for a, b in zip(vec_a, vec_b))

    mag_a = math.sqrt(sum(a ** 2 for a in vec_a))
    mag_b = math.sqrt(sum(b ** 2 for b in vec_b))

    if mag_a == 0 or mag_b == 0:
        return 0.0

    return dot / (mag_a * mag_b)


# ---------------------------------------------------------
# ATS SCORE CALCULATION
# ---------------------------------------------------------

def calc_ats_score(
    resume_text: str,
    jd_text: str,
    fresher_mode: bool = False
) -> dict:

    if not isinstance(resume_text, str):
        resume_text = ""
    if not isinstance(jd_text, str):
        jd_text = ""

    skill_data = compare_skills(resume_text, jd_text)

    jd_skills = skill_data["jd_skills"]
    matched = skill_data["matched_skills"]

    keyword_ratio = (
        len(matched) / len(jd_skills)
        if jd_skills else 0
    )

    exp_matches = re.findall(
        r"(?<![a-z0-9-])(\d{1,2})\s*\+?\s*(?:years?|yrs?)(?![a-z0-9])",
        resume_text.lower()
    )

    exp_years = max(
        (int(y) for y in exp_matches if int(y) <= 50),
        default=0
    )

    has_internship = bool(re.search(
        r"\b(?:intern|internship|trainee|apprentice)s?\b",
        resume_text,
        re.IGNORECASE
    ))

    has_projects = bool(re.search(
        r"\b(?:projects?|built|developed|implemented|created|designed)\b",
        resume_text,
        re.IGNORECASE
    ))

    word_count = len(resume_text.split())

    if fresher_mode:

        experience_criterion = {
            "label": "Internship / Projects Present",
            "pass": has_internship or has_projects
        }

    else:

        experience_criterion = {
            "label": "Relevant Experience (≥2 yrs)",
            "pass": exp_years >= 2
        }

    criteria = [
        {
            "label": "Keyword Match ≥ 50%",
            "pass": keyword_ratio >= 0.5
        },
        experience_criterion,
        {
            "label": "Contact Info Present",
            "pass": bool(
                re.search(r"\b[\w.-]+@[\w.-]+\.\w+\b", resume_text)
                or "linkedin" in resume_text.lower()
                or any(
                    10 <= sum(ch.isdigit() for ch in match.group(0)) <= 15
                    for match in re.finditer(r"(?<!\d)\+?[\d][\d\s\-()]{8,}\d(?!\d)", resume_text)
                )
            )
        },
        {
            "label": "Education Section",
            "pass": bool(re.search(
                r"\b(?:b\.?tech|bachelor|master|m\.?tech|m\.?sc|b\.?sc|b\.?e\.?|mba|ph\.?d|degree|engineering|university|college)(?![a-z0-9])",
                resume_text,
                re.IGNORECASE
            ))
        },
        {
            "label": "Proper Sections",
            "pass": bool(re.search(
                r"\b(?:experience|projects?|skills?|education|summary|objective|work history)\b",
                resume_text,
                re.IGNORECASE
            ))
        },
        {
            "label": "Optimal Length (80–800 words)",
            "pass": 80 <= word_count <= 800
        }
    ]

    pass_count = sum(1 for item in criteria if item["pass"])

    if fresher_mode:

        ats_score = min(
            int(keyword_ratio * 50 + (pass_count / len(criteria)) * 50),
            97
        )

    else:

        ats_score = min(
            int(keyword_ratio * 40 + (pass_count / len(criteria)) * 60),
            97
        )

    return {
        "ats_score": ats_score,
        "criteria": criteria,
        "matched_skills": matched,
        "missing_skills": skill_data["missing_skills"],
        "keyword_ratio": keyword_ratio,
        "exp_years": exp_years,
        "has_internship": has_internship,
        "has_projects": has_projects,
    }


# ---------------------------------------------------------
# CANDIDATE SCORING PIPELINE
# ---------------------------------------------------------

def score_candidate(
    resume_text: str,
    jd_text: str,
    fresher_mode: bool = False
) -> dict:

    ats_data = calc_ats_score(
        resume_text,
        jd_text,
        fresher_mode=fresher_mode
    )

    sim = tfidf_cosine_similarity(resume_text, jd_text)

    resume_skills = extract_skills(resume_text)

    matched = ats_data["matched_skills"]
    keyword_ratio = ats_data["keyword_ratio"]
    exp_years = ats_data["exp_years"]

    if fresher_mode:

        raw = 0.60 * keyword_ratio + 0.40 * sim

        match_score = int(raw * 100)

        if ats_data["has_internship"]:
            match_score += 8

        elif ats_data["has_projects"]:
            match_score += 5

        match_score = max(
            match_score,
            int(keyword_ratio * 55)
        )

        match_score = min(match_score, 95)

    else:

        exp_score = min(exp_years / 4.0, 1.0)

        raw = (
            0.40 * keyword_ratio
            + 0.35 * sim
            + 0.25 * exp_score
        )

        match_score = 0 if raw == 0 else min(
            int(raw * 100 + 10),
            99
        )

    return {
        "match_score": match_score,
        "ats_score": ats_data["ats_score"],
        "criteria": ats_data["criteria"],
        "matched_skills": matched,
        "missing_skills": ats_data["missing_skills"],
        "all_skills": resume_skills,
        "sim": round(sim * 100, 1),
        "skill_score": round(keyword_ratio * 100, 1),
        "exp_years": exp_years,
        "fresher_mode": fresher_mode,
        "has_internship": ats_data["has_internship"],
        "has_projects": ats_data["has_projects"],
    }


def evaluate_must_have(resume_text: str, must_have_skills: list[str]) -> dict:
    """Check whether required must-have skills/keywords appear in resume_text."""
    required = [s.strip() for s in must_have_skills if s and s.strip()]
    if not required:
        return {"required": [], "matched": [], "missing": [], "pass": True}

    extracted = {s.lower() for s in extract_skills(resume_text)}
    text_lower = (resume_text or "").lower()
    matched = []
    missing = []
    for req in required:
        key = req.lower()
        found = key in extracted
        if not found:
            pat = r"(?<![a-z0-9])" + re.escape(key) + r"(?![a-z0-9])"
            found = bool(re.search(pat, text_lower))
        if found:
            matched.append(req)
        else:
            missing.append(req)

    return {
        "required": required,
        "matched": matched,
        "missing": missing,
        "pass": len(missing) == 0,
    }


def highlight_skills_html(
    text: str,
    matched_skills: list[str],
    extra_terms: list[str] | None = None,
    max_chars: int = 3500,
    dark: bool = False,
) -> str:
    """Safely HTML-escape resume text and highlight matched skill aliases with <mark>."""
    raw = (text or "").strip()
    truncated = len(raw) > max_chars
    snippet = raw[:max_chars] + ("..." if truncated else "")
    escaped = html.escape(snippet)

    terms: set[str] = set()
    for sk in matched_skills:
        sk_l = sk.strip().lower()
        if sk_l in SKILL_ALIASES:
            terms.update(SKILL_ALIASES[sk_l])
        elif sk_l:
            terms.add(sk_l)
    if extra_terms:
        for t in extra_terms:
            if t and t.strip():
                terms.add(t.strip().lower())

    if not terms:
        return escaped.replace("\n", "<br>")

    escaped_terms = sorted((html.escape(t) for t in terms if len(t) >= 2), key=len, reverse=True)
    if not escaped_terms:
        return escaped.replace("\n", "<br>")

    pattern = re.compile(
        r"(?<![A-Za-z0-9])(?:" + "|".join(re.escape(t) for t in escaped_terms) + r")(?![A-Za-z0-9])",
        re.IGNORECASE,
    )
    bg = "#166534" if dark else "#BBF7D0"
    fg = "#ECFDF5" if dark else "#14532D"

    highlighted = pattern.sub(
        lambda m: (
            f"<mark style='background:{bg};color:{fg};padding:1px 4px;"
            f"border-radius:3px;font-weight:600'>{m.group(0)}</mark>"
        ),
        escaped,
    )
    return highlighted.replace("\n", "<br>")
