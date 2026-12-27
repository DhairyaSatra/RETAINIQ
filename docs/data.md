# Data

## Telecom customers
The telecom data is IBM's public Telco Customer Churn sample: 7,043 customers, one row each. It has the contract, services, payment method, tenure in months, monthly charge, total charges and whether the customer churned. It is a fictional sample published by IBM, not a real company's customers.

## No dates, so no forecasts
The telecom data has no dates. It records how many months each customer has stayed and whether they left, but not when. Trends over time, seasonality and forecasts are therefore not possible, and the project does not include a forecasting model.

## Missing total charges
Eleven customers have a blank total charge. All of them have a tenure of 0 months, so they have not been billed yet. The staging model stores their total charges as 0.

## E-mail experiment
The e-mail data is Kevin Hillstrom's MineThatData experiment from 2008: 64,000 retail customers who had bought in the past year. Each customer was randomly assigned to a men's e-mail, a women's e-mail or no e-mail. The outcomes are website visit, conversion and spend.

## Why the two datasets are never joined
The telecom customers and the e-mail experiment customers are different people from different businesses. There is no shared customer ID. A predicted e-mail uplift therefore cannot be given for a telecom customer.
