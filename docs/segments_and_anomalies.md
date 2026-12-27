# Segments and billing anomalies

## How segments are made
Segments come from K-means clustering on three fields: tenure, monthly charge and number of add-on services. Three to six clusters were tried, and four gave the best silhouette score, 0.404. The data has no purchase history, so this is not RFM segmentation.

## What each segment looks like
Segment 0 is long-standing customers on cheap plans. Segment 1 is long-standing customers on expensive plans with many add-ons. Segment 2 is newer customers on cheap plans. Segment 3 is newer customers on expensive plans, and it has the highest churn rate.

## What billing anomalies mean
Billing anomalies are the 1% of customers whose billing fields look most unusual to an Isolation Forest. There are no labels saying which bills are really wrong, so the accuracy of this list is unknown. Treat it as a list to review by hand.
