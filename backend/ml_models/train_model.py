"""
Random Forest Bug Prediction Model Training Script.

Features used for training:
- lines_of_code
- num_functions
- num_classes
- cyclomatic_complexity
- max_complexity
- maintainability_index
- nesting_depth
- security_issues_count
- pylint_score
- bandit_score
- num_pylint_issues
- num_try_except
- has_recursion

Labels: 0 = Low risk, 1 = Medium risk, 2 = High risk
"""

import os
import numpy as np
import joblib
from sklearn.ensemble import RandomForestClassifier
from sklearn.model_selection import train_test_split, cross_val_score
from sklearn.metrics import classification_report, confusion_matrix, accuracy_score
from sklearn.preprocessing import StandardScaler


FEATURE_NAMES = [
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

np.random.seed(42)
N = 3000


def generate_low_risk(n):
    return np.column_stack([
        np.random.randint(10, 150, n),       # lines_of_code
        np.random.randint(1, 8, n),          # num_functions
        np.random.randint(0, 3, n),          # num_classes
        np.random.uniform(1.0, 4.0, n),      # cyclomatic_complexity
        np.random.uniform(1.0, 5.0, n),      # max_complexity
        np.random.uniform(65, 100, n),       # maintainability_index
        np.random.randint(1, 3, n),          # nesting_depth
        np.random.randint(0, 1, n),          # security_issues_count
        np.random.uniform(7.5, 10.0, n),     # pylint_score
        np.random.uniform(8.5, 10.0, n),     # bandit_score
        np.random.randint(0, 5, n),          # num_pylint_issues
        np.random.randint(0, 3, n),          # num_try_except
        np.random.randint(0, 2, n),          # has_recursion
    ])


def generate_medium_risk(n):
    return np.column_stack([
        np.random.randint(100, 400, n),      # lines_of_code
        np.random.randint(5, 20, n),         # num_functions
        np.random.randint(1, 5, n),          # num_classes
        np.random.uniform(4.0, 10.0, n),     # cyclomatic_complexity
        np.random.uniform(5.0, 12.0, n),     # max_complexity
        np.random.uniform(35, 65, n),        # maintainability_index
        np.random.randint(2, 5, n),          # nesting_depth
        np.random.randint(1, 5, n),          # security_issues_count
        np.random.uniform(4.0, 7.5, n),      # pylint_score
        np.random.uniform(5.0, 8.5, n),      # bandit_score
        np.random.randint(5, 20, n),         # num_pylint_issues
        np.random.randint(2, 7, n),          # num_try_except
        np.random.randint(0, 2, n),          # has_recursion
    ])


def generate_high_risk(n):
    return np.column_stack([
        np.random.randint(300, 2000, n),     # lines_of_code
        np.random.randint(15, 60, n),        # num_functions
        np.random.randint(3, 15, n),         # num_classes
        np.random.uniform(10.0, 30.0, n),    # cyclomatic_complexity
        np.random.uniform(12.0, 40.0, n),    # max_complexity
        np.random.uniform(0, 35, n),         # maintainability_index
        np.random.randint(5, 12, n),         # nesting_depth
        np.random.randint(5, 25, n),         # security_issues_count
        np.random.uniform(0.0, 4.0, n),      # pylint_score
        np.random.uniform(0.0, 5.0, n),      # bandit_score
        np.random.randint(20, 80, n),        # num_pylint_issues
        np.random.randint(5, 15, n),         # num_try_except
        np.random.randint(0, 2, n),          # has_recursion
    ])


def main():
    print("Generating training data...")
    n_each = N // 3
    X_low = generate_low_risk(n_each)
    X_mid = generate_medium_risk(n_each)
    X_high = generate_high_risk(n_each)

    X = np.vstack([X_low, X_mid, X_high])
    y = np.array([0] * n_each + [1] * n_each + [2] * n_each)

    print(f"Dataset shape: {X.shape}")
    print(f"Class distribution — Low: {n_each}, Medium: {n_each}, High: {n_each}")

    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.2, random_state=42, stratify=y
    )

    print("\nTraining Random Forest Classifier...")
    model = RandomForestClassifier(
        n_estimators=200,
        max_depth=15,
        min_samples_split=5,
        min_samples_leaf=2,
        max_features="sqrt",
        class_weight="balanced",
        random_state=42,
        n_jobs=-1,
    )
    model.fit(X_train, y_train)

    y_pred = model.predict(X_test)
    accuracy = accuracy_score(y_test, y_pred)
    print(f"\nTest Accuracy: {accuracy * 100:.2f}%")

    print("\nClassification Report:")
    print(classification_report(y_test, y_pred, target_names=["Low", "Medium", "High"]))

    print("Confusion Matrix:")
    print(confusion_matrix(y_test, y_pred))

    cv_scores = cross_val_score(model, X, y, cv=5, scoring="accuracy")
    print(f"\n5-Fold CV Accuracy: {cv_scores.mean() * 100:.2f}% (+/- {cv_scores.std() * 100:.2f}%)")

    print("\nTop Feature Importances:")
    importances = model.feature_importances_
    indices = np.argsort(importances)[::-1]
    for i in range(len(FEATURE_NAMES)):
        print(f"  {i+1}. {FEATURE_NAMES[indices[i]]}: {importances[indices[i]]:.4f}")

    os.makedirs(os.path.dirname(os.path.abspath(__file__)), exist_ok=True)
    model_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "bug_predictor.pkl")
    joblib.dump(model, model_path)
    print(f"\nModel saved to: {model_path}")

    return model


if __name__ == "__main__":
    main()
