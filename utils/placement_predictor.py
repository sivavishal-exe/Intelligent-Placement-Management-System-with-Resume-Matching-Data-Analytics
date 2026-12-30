"""Placement probability with XGBoost + explainability (feature importance).

Use real placement records when you have them. `make_synthetic_data` is for demos only:
say clearly in your report that the demo model is trained on synthetic data.
"""
from __future__ import annotations

import joblib
import numpy as np
import pandas as pd
from sklearn.metrics import accuracy_score, f1_score, precision_score, recall_score, roc_auc_score
from sklearn.model_selection import train_test_split

try:
    from xgboost import XGBClassifier
    HAS_XGB = True
except Exception:  # fall back so the app still runs
    from sklearn.ensemble import GradientBoostingClassifier
    HAS_XGB = False

FEATURES = ["cgpa", "skills_count", "certifications", "projects", "internships", "backlogs"]
TARGET = "placed"


def make_synthetic_data(n: int = 1500, seed: int = 42) -> pd.DataFrame:
    rng = np.random.default_rng(seed)
    df = pd.DataFrame({
        "cgpa": np.clip(rng.normal(7.2, 0.9, n), 5, 10).round(2),
        "skills_count": rng.poisson(8, n),
        "certifications": rng.poisson(1.5, n),
        "projects": rng.poisson(2, n),
        "internships": rng.poisson(0.7, n),
        "backlogs": rng.poisson(0.4, n),
    })
    logit = (-8.0 + 0.85 * df.cgpa + 0.10 * df.skills_count + 0.20 * df.certifications
             + 0.30 * df.projects + 0.55 * df.internships - 0.60 * df.backlogs
             + rng.normal(0, 0.8, n))
    df[TARGET] = (rng.random(n) < 1 / (1 + np.exp(-logit))).astype(int)
    return df


class PlacementPredictor:
    def __init__(self):
        self.model = None

    def train(self, df: pd.DataFrame | None = None) -> dict:
        df = make_synthetic_data() if df is None else df.copy()
        missing_cols = [c for c in FEATURES + [TARGET] if c not in df.columns]
        if missing_cols:
            raise ValueError(f"Missing required columns: {missing_cols}")
        for col in FEATURES + [TARGET]:
            df[col] = pd.to_numeric(df[col], errors="coerce")
        if df[FEATURES + [TARGET]].isna().any().any():
            raise ValueError("Placement dataset contains missing or non-numeric values.")
        if np.isinf(df[FEATURES + [TARGET]].to_numpy(dtype=float)).any():
            raise ValueError("Placement dataset contains infinite values.")
        df[TARGET] = df[TARGET].astype(int)
        if len(df) < 4 or df[TARGET].nunique() < 2:
            raise ValueError("Placement dataset must contain at least 4 rows and 2 classes.")

        class_counts = df[TARGET].value_counts()
        stratify = (
            df[TARGET]
            if class_counts.min() >= 2 and int(round(len(df) * 0.2)) >= df[TARGET].nunique()
            else None
        )
        X_tr, X_te, y_tr, y_te = train_test_split(
            df[FEATURES], df[TARGET], test_size=0.2, random_state=42, stratify=stratify)
        if HAS_XGB:
            self.model = XGBClassifier(n_estimators=200, max_depth=3, learning_rate=0.08,
                                       subsample=0.9, eval_metric="logloss", random_state=42)
        else:
            self.model = GradientBoostingClassifier(random_state=42)
        self.model.fit(X_tr, y_tr)
        pred, proba = self.model.predict(X_te), self.model.predict_proba(X_te)[:, 1]
        roc_auc = round(roc_auc_score(y_te, proba), 3) if len(np.unique(y_te)) > 1 else None
        return {"accuracy": round(accuracy_score(y_te, pred), 3),
                "precision": round(precision_score(y_te, pred, zero_division=0), 3),
                "recall": round(recall_score(y_te, pred, zero_division=0), 3),
                "f1": round(f1_score(y_te, pred, zero_division=0), 3),
                "roc_auc": roc_auc,
                "model": "XGBoost" if HAS_XGB else "GradientBoosting (xgboost not installed)"}

    def predict(self, student: dict) -> float:
        """Placement probability 0-100 for one student dict with the FEATURES keys."""
        if self.model is None:
            raise RuntimeError("Model must be trained or loaded before calling predict().")
        row = pd.DataFrame([student])[FEATURES]
        return round(float(self.model.predict_proba(row)[0, 1]) * 100, 1)

    def feature_importance(self) -> dict[str, float]:
        """Global explainability: which factors matter most (sums to 100)."""
        if self.model is None:
            raise RuntimeError("Model must be trained or loaded before calling feature_importance().")
        imp = self.model.feature_importances_
        out = {f: round(float(v) * 100, 1) for f, v in zip(FEATURES, imp)}
        return dict(sorted(out.items(), key=lambda kv: kv[1], reverse=True))

    def explain(self, student: dict) -> dict[str, float]:
        """Local explainability for one student (XGBoost only): + helps, - hurts."""
        if self.model is None:
            raise RuntimeError("Model must be trained or loaded before calling explain().")
        if not HAS_XGB or not hasattr(self.model, "get_booster"):
            return {}
        import xgboost as xgb
        contribs = self.model.get_booster().predict(
            xgb.DMatrix(pd.DataFrame([student])[FEATURES]), pred_contribs=True)[0][:-1]
        out = {f: round(float(c), 2) for f, c in zip(FEATURES, contribs)}
        return dict(sorted(out.items(), key=lambda kv: abs(kv[1]), reverse=True))

    def save(self, path: str = "placement_model.joblib"):
        joblib.dump(self.model, path)

    def load(self, path: str = "placement_model.joblib"):
        """Load a trusted local joblib model file (uses pickle internally)."""
        self.model = joblib.load(path)
        return self
