"""Churn model: XGBoost tuned with Optuna, compared against logistic regression.

Writes analytics.churn_scores (out-of-fold probability and top drivers per customer).
"""
import numpy as np
import optuna
import pandas as pd
import xgboost as xgb
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import average_precision_score, brier_score_loss, roc_auc_score
from sklearn.model_selection import StratifiedKFold, cross_val_predict, cross_val_score, train_test_split
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

from common import ROOT, read, save_metrics, write_table

SEED = 42
FIXED = {"enable_categorical": True, "tree_method": "hist", "eval_metric": "logloss", "random_state": SEED}


def features(df: pd.DataFrame) -> pd.DataFrame:
    X = df.drop(columns=["customer_id", "churned"])
    text = X.select_dtypes(include=["object", "string"]).columns
    return X.astype({c: "category" for c in text})


def scores(y, p) -> dict:
    return {"roc_auc": round(float(roc_auc_score(y, p)), 4),
            "pr_auc": round(float(average_precision_score(y, p)), 4),
            "brier": round(float(brier_score_loss(y, p)), 4)}


def main() -> None:
    df = read("select * from analytics.customers order by customer_id")
    X, y = features(df), df["churned"].astype(int)
    X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, stratify=y, random_state=SEED)
    cv = StratifiedKFold(5, shuffle=True, random_state=SEED)

    def objective(trial):
        model = xgb.XGBClassifier(
            n_estimators=trial.suggest_int("n_estimators", 100, 600),
            learning_rate=trial.suggest_float("learning_rate", 0.01, 0.2, log=True),
            max_depth=trial.suggest_int("max_depth", 2, 6),
            min_child_weight=trial.suggest_int("min_child_weight", 1, 10),
            subsample=trial.suggest_float("subsample", 0.6, 1.0),
            colsample_bytree=trial.suggest_float("colsample_bytree", 0.5, 1.0),
            reg_lambda=trial.suggest_float("reg_lambda", 0.1, 10, log=True),
            **FIXED,
        )
        return cross_val_score(model, X_train, y_train, cv=cv, scoring="roc_auc").mean()

    optuna.logging.set_verbosity(optuna.logging.WARNING)
    study = optuna.create_study(direction="maximize", sampler=optuna.samplers.TPESampler(seed=SEED))
    study.optimize(objective, n_trials=50)

    model = xgb.XGBClassifier(**study.best_params, **FIXED).fit(X_train, y_train)
    baseline = make_pipeline(StandardScaler(), LogisticRegression(max_iter=2000))
    dummies = pd.get_dummies(X).astype(float)
    baseline.fit(dummies.loc[X_train.index], y_train)

    (ROOT / "models").mkdir(exist_ok=True)
    model.save_model(ROOT / "models" / "churn.ubj")

    # Scores for the agent: each customer is scored by a model that did not train on them.
    best = xgb.XGBClassifier(**study.best_params, **FIXED)
    oof = cross_val_predict(best, X, y, cv=cv, method="predict_proba")[:, 1]
    # SHAP-style contributions come built into XGBoost; keep the three that push risk up most.
    full = xgb.XGBClassifier(**study.best_params, **FIXED).fit(X, y)
    contrib = full.get_booster().predict(xgb.DMatrix(X, enable_categorical=True), pred_contribs=True)[:, :-1]
    drivers = [", ".join(f"{X.columns[j]}={X.iloc[i, j]}" for j in np.argsort(-row)[:3] if row[j] > 0)
               for i, row in enumerate(contrib)]
    write_table(pd.DataFrame({"customer_id": df["customer_id"], "churn_probability": oof.round(4),
                              "top_risk_drivers": drivers}), "analytics.churn_scores")

    save_metrics("churn", {
        "customers": len(df), "churn_rate": round(float(y.mean()), 4), "test_customers": len(y_test),
        "cv_roc_auc_best_trial": round(float(study.best_value), 4),
        "test_xgboost": scores(y_test, model.predict_proba(X_test)[:, 1]),
        "test_logistic_baseline": scores(y_test, baseline.predict_proba(dummies.loc[X_test.index])[:, 1]),
        "best_params": study.best_params,
    })


if __name__ == "__main__":
    main()
