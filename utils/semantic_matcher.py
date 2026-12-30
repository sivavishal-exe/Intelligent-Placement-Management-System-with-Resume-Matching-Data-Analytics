"""Semantic resume <-> job matching.

DistilBERT sentence embeddings + cosine similarity, so "Flask" can relate to
"REST APIs" even when the exact word is missing. If sentence-transformers is not
installed (or the model cannot download), it falls back to TF-IDF so the app never breaks.
"""
from __future__ import annotations

import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

MODEL_NAME = "sentence-transformers/multi-qa-distilbert-cos-v1"


def _chunks(text: str, size: int = 180) -> list[str]:
    """Split long text into ~180-word pieces (the model reads ~256 tokens at a time)."""
    words = text.split()
    return [" ".join(words[i:i + size]) for i in range(0, len(words), size)] or [""]


class SemanticMatcher:
    def __init__(self, model_name: str = MODEL_NAME):
        self.model = None
        self.backend = "tfidf"
        try:
            from sentence_transformers import SentenceTransformer
            self.model = SentenceTransformer(model_name)
            self.backend = "distilbert"
        except Exception:
            pass  # not installed or offline -> TF-IDF fallback

    def embed(self, texts: list[str]) -> np.ndarray:
        """Normalized sentence vectors (only for the distilbert backend)."""
        return self.model.encode(texts, normalize_embeddings=True)

    def embed_document(self, text: str) -> np.ndarray:
        """One vector for a long document = average of its chunk vectors."""
        vec = self.embed(_chunks(text)).mean(axis=0)
        return vec / (np.linalg.norm(vec) or 1.0)

    def score(self, resume_text: str, job_text: str) -> float:
        """Match score 0-100."""
        if not resume_text or not job_text or not resume_text.strip() or not job_text.strip():
            return 0.0
        if self.backend == "distilbert":
            sim = float(self.embed_document(resume_text) @ self.embed_document(job_text))
        else:
            try:
                tfidf = TfidfVectorizer(stop_words="english").fit_transform([resume_text, job_text])
                sim = float(cosine_similarity(tfidf[0], tfidf[1])[0, 0])
            except ValueError:
                return 0.0
        return round(max(0.0, min(sim, 1.0)) * 100, 2)

    def rank(self, resumes: dict[str, str], job_text: str) -> list[tuple[str, float]]:
        """resumes = {file_name: text}. Returns [(file_name, score)] best first."""
        scored = [(name, self.score(text, job_text)) for name, text in resumes.items()]
        return sorted(scored, key=lambda x: x[1], reverse=True)


def hybrid_score(semantic: float, skill_overlap: float, w: float = 0.7) -> float:
    """Final score = w * meaning match + (1 - w) * exact skill overlap (both 0-100)."""
    return round(w * semantic + (1 - w) * skill_overlap, 2)
