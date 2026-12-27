select
    customerid as customer_id,
    gender,
    seniorcitizen = '1' as is_senior,
    partner = 'Yes' as has_partner,
    dependents = 'Yes' as has_dependents,
    cast(tenure as integer) as tenure_months,
    phoneservice as phone_service,
    multiplelines as multiple_lines,
    internetservice as internet_service,
    onlinesecurity as online_security,
    onlinebackup as online_backup,
    deviceprotection as device_protection,
    techsupport as tech_support,
    streamingtv as streaming_tv,
    streamingmovies as streaming_movies,
    contract,
    paperlessbilling = 'Yes' as paperless_billing,
    paymentmethod as payment_method,
    cast(monthlycharges as double precision) as monthly_charges,
    -- blank for the 11 customers who have not been billed yet (tenure 0)
    coalesce(cast(nullif(trim(totalcharges), '') as double precision), 0) as total_charges,
    churn = 'Yes' as churned
from {{ source('raw', 'telco') }}
