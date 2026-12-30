"""Resume quality analysis, rewrite suggestions, and tailored interview preparation."""
from __future__ import annotations

import re

ACTION_VERBS = {
    "architected", "automated", "built", "created", "delivered", "deployed",
    "designed", "developed", "engineered", "improved", "implemented", "launched",
    "led", "migrated", "optimized", "reduced", "scaled", "trained", "tuned",
}

_TECH_QUESTIONS = {
    "python": "Explain how Python manages memory and when you would use generators or async I/O.",
    "machine learning": "How do you prevent overfitting and handle class imbalance in a real dataset?",
    "deep learning": "What causes vanishing gradients, and how do normalization and skip connections help?",
    "scikit-learn": "Why should preprocessing fit only on training folds inside a scikit-learn Pipeline?",
    "tensorflow": "Compare TensorFlow eager execution vs compiled tf.function graphs.",
    "pytorch": "Walk through a PyTorch training loop and explain why optimizer.zero_grad() is required.",
    "nlp": "Compare bag-of-words / TF-IDF representations with contextual transformer embeddings.",
    "tf-idf": "What does IDF penalize, and when does TF-IDF outperform dense embeddings?",
    "bert": "How does BERT's self-attention capture bidirectional context compared to causal models?",
    "embeddings": "How do you normalize and evaluate cosine similarity for document embeddings?",
    "pandas": "How do you optimize memory and vectorized operations on large pandas DataFrames?",
    "numpy": "Explain broadcasting rules in NumPy and why vectorized code beats Python loops.",
    "sql": "Explain the difference between INNER, LEFT JOIN, and window functions like ROW_NUMBER().",
    "mysql": "How do composite B-tree indexes speed up filtered MySQL queries?",
    "postgresql": "When would you use JSONB or partial indexes in PostgreSQL?",
    "rest api": "What makes an API RESTful, and which HTTP status codes map to validation vs auth errors?",
    "fastapi": "How does FastAPI use Pydantic and ASGI to validate payloads and handle concurrency?",
    "flask": "How do you structure Flask blueprints and handle production WSGI deployment?",
    "django": "Explain Django's ORM select_related vs prefetch_related to avoid N+1 queries.",
    "docker": "How do multi-stage Docker builds reduce image size and attack surface?",
    "kubernetes": "Contrast a Kubernetes Deployment, Service, and ConfigMap.",
    "aws": "How would you deploy an ML inference service securely using EC2/ECS and S3?",
    "gcp": "What GCP services suit containerized APIs and scheduled batch jobs?",
    "react": "Explain React state reconciliation, memoization, and avoiding stale closures in hooks.",
    "javascript": "Explain the JavaScript event loop, microtasks, and Promise error propagation.",
    "typescript": "How do discriminated unions and generics improve API client safety in TypeScript?",
    "power bi": "Contrast star-schema relationships vs flat tables in Power BI DAX performance.",
    "dsa": "Discuss time/space trade-offs between hash maps, heaps, and balanced trees.",
    "git": "Contrast git rebase vs merge and how you resolve conflicts cleanly.",
}


def analyze_resume_coach(candidate: dict, jd_skills: list[str]) -> dict:
    """Analyze resume quality signals and generate tailored feedback & interview questions."""
    text = candidate.get("text", "") or ""
    text_lower = text.lower()
    matched = list(candidate.get("matched_skills", []))
    missing = list(candidate.get("missing_skills", []))
    word_count = len(text.split())

    found_verbs = sorted({
        v for v in ACTION_VERBS
        if re.search(rf"\b{re.escape(v)}\b", text_lower)
    })

    metrics_matches = re.findall(
        r"\b\d+(?:\.\d+)?%|\b\d+(?:k|m|x|\+)\b|\$\d[\d,]*",
        text_lower,
    )
    has_email = bool(re.search(r"\b[\w.-]+@[\w.-]+\.\w+\b", text))
    has_linkedin = "linkedin" in text_lower
    has_github = "github" in text_lower

    # Sub-scores (0-100)
    action_score = min(100, int(round(len(found_verbs) / 5 * 100)))
    impact_score = min(100, int(round(len(metrics_matches) / 4 * 100)))
    links_score = int(round(((1 if has_email else 0) + (1 if has_linkedin else 0) + (1 if has_github else 0)) / 3 * 100))
    length_score = 100 if 200 <= word_count <= 700 else (70 if 80 <= word_count <= 800 else 35)

    tips: list[str] = []
    if len(found_verbs) < 3:
        tips.append("Start bullet points with strong engineering action verbs (e.g., Built, Designed, Optimized, Deployed).")
    if len(metrics_matches) < 2:
        tips.append("Add quantifiable results to your projects/experience (e.g., 'Improved accuracy by 12%', 'Reduced API latency by 40%').")
    if not has_github:
        tips.append("Include a GitHub portfolio link showcasing live repositories and READMEs.")
    if not has_linkedin:
        tips.append("Add your LinkedIn profile URL to improve recruiter and ATS contact completeness.")
    if word_count < 120:
        tips.append("Resume looks brief — expand project architecture, datasets, tools used, and measurable outcomes.")
    elif word_count > 800:
        tips.append("Trim redundant wording to keep your resume concise (ideally 1–2 pages / 300–700 words).")
    if missing:
        top_missing = ", ".join(missing[:5])
        tips.append(f"Close key JD gaps or highlight relevant coursework/projects covering: {top_missing}.")
    if not tips:
        tips.append("Strong resume structure and keyword alignment! Tailor your top 3 bullets to mirror the target role's terminology.")

    # Interview questions
    verify_qs = [
        {
            "topic": skill,
            "question": _TECH_QUESTIONS.get(
                skill.lower(),
                f"Describe a real project where you used {skill}, including design choices and trade-offs.",
            ),
        }
        for skill in matched[:5]
    ]
    prep_qs = [
        {
            "topic": skill,
            "question": _TECH_QUESTIONS.get(
                skill.lower(),
                f"What core concepts of {skill} should you master to contribute in this role?",
            ),
        }
        for skill in missing[:4]
    ]
    behavioral_qs = [
        "Walk me through the hardest technical bug or bottleneck in your top project and how you diagnosed it.",
        "Tell me about a time you collaborated across a team disagreement or tight deadline.",
    ]

    return {
        "word_count": word_count,
        "found_verbs": found_verbs,
        "metrics_count": len(metrics_matches),
        "has_email": has_email,
        "has_linkedin": has_linkedin,
        "has_github": has_github,
        "action_score": action_score,
        "impact_score": impact_score,
        "links_score": links_score,
        "length_score": length_score,
        "tips": tips,
        "verify_questions": verify_qs,
        "prep_questions": prep_qs,
        "behavioral_questions": behavioral_qs,
        "jd_skill_count": len(jd_skills),
    }
