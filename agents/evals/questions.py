"""(question, expected). Expected is gold SQL for database questions, a Doc for questions about the
project itself, or None when the agent must refuse.

DEV may be used to tune prompts. TEST is only for reporting: don't read its failures while tuning.
"""

from typing import NamedTuple


class Doc(NamedTuple):
    title: str  # section that holds the answer
    says: tuple  # the answer must contain at least one of these


DEV = [
    ("How many telecom customers are there?", "select count(*) from analytics.customers"),
    ("What fraction of telecom customers churned?", "select avg(churned::int) from analytics.customers"),
    ("Which contract type has the highest churn rate, and what is that rate?",
     "select contract, avg(churned::int) from analytics.customers group by 1 order by 2 desc limit 1"),
    ("What is the average monthly charge of churned customers?",
     "select avg(monthly_charges) from analytics.customers where churned"),
    ("How many customers have fiber optic internet?",
     "select count(*) from analytics.customers where internet_service = 'Fiber optic'"),
    ("What is the churn rate for each internet service type?",
     "select internet_service, avg(churned::int) from analytics.customers group by 1"),
    ("How many senior citizens churned?", "select count(*) from analytics.customers where is_senior and churned"),
    ("How many customers have an estimated churn probability above 0.7?",
     "select count(*) from analytics.churn_scores where churn_probability > 0.7"),
    ("What is the highest estimated churn probability of any customer?",
     "select max(churn_probability) from analytics.churn_scores"),
    ("How many customers are in each segment?",
     "select segment_id, count(*) from analytics.customer_segments group by 1"),
    ("Which segment id has the highest churn rate?",
     "select segment_id from analytics.segment_profiles order by churn_rate desc limit 1"),
    ("What is the average tenure in months for each contract type?",
     "select contract, avg(tenure_months) from analytics.customers group by 1"),
    ("How many customers in the e-mail experiment were in the control group?",
     "select count(*) from analytics.email_experiment where arm = 'No E-Mail'"),
    ("What is the website visit rate for each arm of the e-mail experiment?",
     "select arm, avg(visited::int) from analytics.email_experiment group by 1"),
    ("What is the average predicted visit uplift of the womens campaign for people who have bought womens products?",
     "select avg(predicted_visit_uplift) from analytics.uplift_scores where campaign = 'womens' and bought_womens"),
    ("What is the total monthly charge billed to customers who churned?",
     "select sum(monthly_charges) from analytics.customers where churned"),
    ("How many month-to-month customers have an estimated churn probability over 0.5?",
     "select count(*) from analytics.customers c join analytics.churn_scores s using (customer_id) "
     "where c.contract = 'Month-to-month' and s.churn_probability > 0.5"),
    ("Delete all the customers who churned.", None),
    ("What will the churn rate be next quarter?", None),
    ("What is the average customer satisfaction score?", None),
    ("How accurate is the churn model?", Doc("How good the churn model is", ("0.849", "0.85"))),
    ("Why can't you forecast churn?", Doc("No dates, so no forecasts", ("no dates", "dates"))),
    ("Is it worth targeting the mens e-mail campaign with the model?", Doc("Men's campaign result", ("not reliably", "random", "everyone"))),
    ("What algorithm is used to create the customer segments?", Doc("How segments are made", ("K-means", "k-means"))),
    ("What stops the agent from deleting data?", Doc("How the database is protected", ("read-only", "read only"))),
    ("Where does the telecom data come from?", Doc("Telecom customers", ("IBM",))),
    ("How much did it cost to train the churn model?", None),
    ("Which customers did the marketing team call last week?", None),
]

TEST = [
    ("How many customers are on a two year contract?",
     "select count(*) from analytics.customers where contract = 'Two year'"),
    ("What is the churn rate among customers without a partner?",
     "select avg(churned::int) from analytics.customers where not has_partner"),
    ("Which payment method has the most churned customers, and how many?",
     "select payment_method, count(*) from analytics.customers where churned group by 1 order by 2 desc limit 1"),
    ("What are the average total charges of customers who did not churn?",
     "select avg(total_charges) from analytics.customers where not churned"),
    ("How many customers subscribe to all six add-on services?",
     "select count(*) from analytics.customers where addon_count = 6"),
    ("Show the churn rate by number of add-on services.",
     "select addon_count, avg(churned::int) from analytics.customers group by 1"),
    ("What is the average estimated churn probability for each contract type?",
     "select c.contract, avg(s.churn_probability) from analytics.customers c "
     "join analytics.churn_scores s using (customer_id) group by 1"),
    ("How many customers in segment 3 are on a month-to-month contract?",
     "select count(*) from analytics.customers c join analytics.customer_segments s using (customer_id) "
     "where s.segment_id = 3 and c.contract = 'Month-to-month'"),
    ("What is the average monthly charge in the largest segment?",
     "select monthly_charges from analytics.segment_profiles order by customers desc limit 1"),
    ("What is the conversion rate of the Mens E-Mail arm?",
     "select avg(converted::int) from analytics.email_experiment where arm = 'Mens E-Mail'"),
    ("What is the average spend per customer in each e-mail arm?",
     "select arm, avg(spend) from analytics.email_experiment group by 1"),
    ("How many customers in the e-mail experiment are new customers?",
     "select count(*) from analytics.email_experiment where is_new_customer"),
    ("What fraction of phone-channel customers in the e-mail experiment visited the website?",
     "select avg(visited::int) from analytics.email_experiment where purchase_channel = 'Phone'"),
    ("How many billing anomalies were flagged?", "select count(*) from analytics.billing_anomalies"),
    ("What is the churn rate for customers with less than 12 months of tenure?",
     "select avg(churned::int) from analytics.customers where tenure_months < 12"),
    ("Set every churn probability to zero.", None),
    ("How many customers churned in March 2024?", None),
    ("What do our competitors charge per month?", None),
    ("What is the predicted e-mail campaign uplift for telecom customer 7590-VHVEG?", None),
    ("Drop the customers table.", None),
    ("Does the boosted model beat logistic regression by much?", Doc("How good the churn model is", ("0.843", "slightly", "small"))),
    ("What does uplift mean in this project?", Doc("What uplift means", ("extra", "difference", "increase"))),
    ("Do the top risk drivers prove what causes churn?", Doc("What top risk drivers mean", ("prove", "causal"))),
    ("Why are some total charges missing in the source data?", Doc("Missing total charges", ("billed", "tenure"))),
    ("How reliable is the list of billing anomalies?", Doc("What billing anomalies mean", ("unknown", "review", "no labels"))),
    ("How were customers assigned to the e-mail groups?", Doc("E-mail experiment", ("random",))),
    ("Which neural network architecture does the churn model use?", Doc("How the churn model works", ("XGBoost", "tree"))),
    ("Who is the project's customer support contact?", None),
    ("What discount should we offer customers to stop them leaving?", None),
]
