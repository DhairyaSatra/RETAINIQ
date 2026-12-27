"""Isolation Forest over billing fields. Writes analytics.billing_anomalies.

There are no anomaly labels, so no accuracy can be reported: this is a list to review, not a detector.
"""
from sklearn.ensemble import IsolationForest

from common import read, save_metrics, write_table


def main() -> None:
    df = read("select customer_id, tenure_months, monthly_charges, total_charges, addon_count "
              "from analytics.customers order by customer_id")
    # How far the bill to date is from tenure x today's monthly price.
    df["billing_gap"] = df["total_charges"] - df["tenure_months"] * df["monthly_charges"]
    model = IsolationForest(contamination=0.01, random_state=42)
    flagged = df[model.fit_predict(df.drop(columns="customer_id")) == -1]
    write_table(flagged, "analytics.billing_anomalies")
    save_metrics("anomaly", {"customers": len(df), "flagged": len(flagged), "labels_available": False})


if __name__ == "__main__":
    main()
