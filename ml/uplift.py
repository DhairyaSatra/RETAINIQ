"""Uplift on the randomised Hillstrom e-mail experiment (outcome: website visit).

T-learner: one model on e-mailed customers, one on the control group, uplift = difference.
Every prediction is out-of-fold. Writes analytics.uplift_scores.
"""
import numpy as np
import pandas as pd
import xgboost as xgb
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import StratifiedKFold
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

from common import read, save_metrics, write_table

FEATURES = ["months_since_purchase", "past_year_spend", "bought_mens", "bought_womens",
            "area_type", "is_new_customer", "purchase_channel"]
CAMPAIGNS = {"mens": "Mens E-Mail", "womens": "Womens E-Mail"}
LEARNERS = {
    "logistic": lambda: make_pipeline(StandardScaler(), LogisticRegression(max_iter=2000)),
    "xgboost": lambda: xgb.XGBClassifier(n_estimators=150, max_depth=3, learning_rate=0.03, random_state=42),
}


def qini(score: np.ndarray, y: np.ndarray, t: np.ndarray) -> float:
    """Area between the Qini curve and random targeting, per treated customer. 0 means no better than random."""
    order = np.argsort(-score, kind="stable")
    y, t = y[order], t[order]
    n_t, n_c = np.cumsum(t), np.cumsum(1 - t)
    gain = np.cumsum(y * t) - np.cumsum(y * (1 - t)) * n_t / np.maximum(n_c, 1)
    random_line = gain[-1] * np.arange(1, len(y) + 1) / len(y)
    return float(np.mean(gain - random_line) / n_t[-1])


def lift(y: np.ndarray, t: np.ndarray) -> float:
    return float(y[t == 1].mean() - y[t == 0].mean())


def out_of_fold(make, X: pd.DataFrame, y: np.ndarray, t: np.ndarray) -> np.ndarray:
    uplift = np.zeros(len(y))
    for train, test in StratifiedKFold(5, shuffle=True, random_state=42).split(X, t * 2 + y):
        p = {arm: make().fit(X.iloc[train][t[train] == arm], y[train][t[train] == arm])
                    .predict_proba(X.iloc[test])[:, 1] for arm in (0, 1)}
        uplift[test] = p[1] - p[0]
    return uplift


def evaluate(score, y, t, rng) -> dict:
    top = np.argsort(-score, kind="stable")[: int(0.3 * len(y))]
    boot = [qini(score[i], y[i], t[i]) for i in (rng.integers(0, len(y), len(y)) for _ in range(500))]
    low, high = np.percentile(boot, [2.5, 97.5])
    return {"qini": round(qini(score, y, t), 5), "qini_95ci": [round(float(low), 5), round(float(high), 5)],
            "visit_uplift_top30": round(lift(y[top], t[top]), 4)}


def main() -> None:
    df = read("select * from analytics.email_experiment")
    rng = np.random.default_rng(42)
    metrics, tables = {}, []
    for name, arm in CAMPAIGNS.items():
        part = df[df["arm"].isin([arm, "No E-Mail"])].reset_index(drop=True)
        X = pd.get_dummies(part[FEATURES]).astype(float)
        y, t = part["visited"].to_numpy(int), part["emailed"].to_numpy(int)
        result = {"customers": len(part), "visit_uplift_everyone": round(lift(y, t), 4)}
        for learner, make in LEARNERS.items():
            score = out_of_fold(make, X, y, t)
            result[learner] = evaluate(score, y, t, rng)
            if learner == "logistic":  # fixed up front, not picked from these results
                tables.append(part[FEATURES].assign(campaign=name, predicted_visit_uplift=score.round(4)))
        metrics[name] = result
    write_table(pd.concat(tables, ignore_index=True), "analytics.uplift_scores")
    save_metrics("uplift", metrics)


if __name__ == "__main__":
    main()
