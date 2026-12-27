# Churn model

## How the churn model works
The churn model is XGBoost, a gradient-boosted tree model. It uses every customer field except the ID and the outcome. Optuna tuned seven settings over 50 trials, using 5-fold cross-validation on the training customers.

## How good the churn model is
On 1,409 held-out customers the model reaches a ROC-AUC of 0.849, a PR-AUC of 0.672 and a Brier score of 0.134. A plain logistic regression reaches a ROC-AUC of 0.843, so the boosted model is only slightly better.

## Where churn probabilities come from
Each customer's churn probability is out-of-fold: it comes from a model that did not see that customer during training. Scoring customers with a model trained on them would make the probabilities look better than they are.

## What top risk drivers mean
The top risk drivers are the fields that push a customer's predicted risk up the most, measured with XGBoost's built-in SHAP-style contributions. They describe what the model relies on. They do not prove that a field causes churn.
