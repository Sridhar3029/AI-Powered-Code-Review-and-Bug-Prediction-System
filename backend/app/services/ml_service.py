import os
import joblib
import numpy as np
from typing import Dict, Any, Tuple
from app.config import settings

_model = None
_feature_names = [
    "lines_of_code",
    "num_functions",
    "num_classes",
    "cyclomatic_complexity",
    "max_complexity",
    "maintainability_index",
    "nesting_depth",
    "security_issues_count",
    "pylint_score",
    "bandit_score",
    "num_pylint_issues",
    "num_try_except",
    "has_recursion",
]

RISK_LABELS = {0: "Low", 1: "Medium", 2: "High"}


def _load_model():
    global _model
    if _model is None:
        model_path = settings.ML_MODEL_PATH
        if os.path.exists(model_path):
            _model = joblib.load(model_path)
        else:
            _model = None
    return _model


def _rule_based_predict(features: Dict[str, Any]) -> Tuple[str, float]:
    score = 0

    loc = features.get("lines_of_code", 0)
    if loc > 500:
        score += 2
    elif loc > 200:
        score += 1

    complexity = features.get("cyclomatic_complexity", 1)
    if complexity > 10:
        score += 3
    elif complexity > 5:
        score += 1

    security = features.get("security_issues_count", 0)
    if security > 5:
        score += 3
    elif security > 2:
        score += 2
    elif security > 0:
        score += 1

    mi = features.get("maintainability_index", 50)
    if mi < 20:
        score += 2
    elif mi < 50:
        score += 1

    pylint = features.get("pylint_score", 10)
    if pylint < 4:
        score += 2
    elif pylint < 7:
        score += 1

    pylint_issues = features.get("num_pylint_issues", 0)
    if pylint_issues > 20:
        score += 2
    elif pylint_issues > 10:
        score += 1

    nesting = features.get("nesting_depth", 0)
    if nesting > 5:
        score += 1

    if score >= 7:
        risk = "High"
        prob = min(0.95, 0.7 + (score - 7) * 0.05)
    elif score >= 3:
        risk = "Medium"
        prob = 0.4 + (score - 3) * 0.05
    else:
        risk = "Low"
        prob = max(0.05, 0.1 + score * 0.05)

    return risk, round(prob, 3)


def predict_bug_risk(features: Dict[str, Any]) -> Tuple[str, float]:
    model = _load_model()

    if model is not None:
        try:
            feature_vector = np.array([[features.get(f, 0) for f in _feature_names]])
            prediction = model.predict(feature_vector)[0]
            probabilities = model.predict_proba(feature_vector)[0]
            risk = RISK_LABELS.get(int(prediction), "Low")
            probability = round(float(max(probabilities)), 3)
            return risk, probability
        except Exception:
            pass

    return _rule_based_predict(features)
