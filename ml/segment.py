"""K-means segments on tenure, monthly charge and add-on count. Writes analytics.customer_segments.

The data has no purchase history, so this is not RFM.
"""
import pandas as pd
from sklearn.cluster import KMeans
from sklearn.metrics import silhouette_score
from sklearn.preprocessing import StandardScaler

from common import read, save_metrics, write_table

COLS = ["tenure_months", "monthly_charges", "addon_count"]


def main() -> None:
    df = read("select * from analytics.customers order by customer_id")
    Z = StandardScaler().fit_transform(df[COLS])
    fits = {k: KMeans(k, n_init=10, random_state=42).fit_predict(Z) for k in range(3, 7)}
    sil = {k: round(float(silhouette_score(Z, labels)), 4) for k, labels in fits.items()}
    k = max(sil, key=sil.get)
    df["segment_id"] = fits[k]
    write_table(df[["customer_id", "segment_id"]], "analytics.customer_segments")

    profile = df.groupby("segment_id").agg(
        customers=("customer_id", "size"), tenure_months=("tenure_months", "mean"),
        monthly_charges=("monthly_charges", "mean"), addon_count=("addon_count", "mean"),
        churn_rate=("churned", "mean")).round(3).reset_index()
    write_table(profile, "analytics.segment_profiles")
    save_metrics("segments", {"silhouette_by_k": sil, "chosen_k": k, "profiles": profile.to_dict("records")})


if __name__ == "__main__":
    main()
