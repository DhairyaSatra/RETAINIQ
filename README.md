# RetainIQ: customer retention analytics with a question-answering agent

> **Framing note:** "RetainIQ" is a codename for a *hypothetical* company. This is a personal portfolio project, not a shipped product or the work of any employer.

Ask a question in plain English and get an answer computed from the database, or from the project's own documents. Behind it are a churn model, customer segments and an uplift model, all built on real public data.

**Status:** runs locally end to end. See [Not built yet](#not-built-yet).

## Results

Every number comes from a file in [`models/`](models/), written by the code in this repo.

**Churn** (7,043 customers, 26.5% churned, 1,409 held out)

| Model | ROC-AUC | PR-AUC | Brier |
|---|---|---|---|
| XGBoost, tuned with Optuna (50 trials) | 0.849 | 0.672 | 0.134 |
| Logistic regression baseline | 0.843 | 0.661 | 0.137 |

Boosting is only slightly better than the simple baseline here.

**Uplift** (randomised e-mail experiment, outcome: website visit, out-of-fold T-learner with logistic regression)

| Campaign | Uplift, everyone | Uplift, top 30% by model | Qini per treated customer (95% CI) |
|---|---|---|---|
| Women's | +4.5 points | +7.5 points | 0.0078 (0.0059 to 0.0098) |
| Men's | +7.7 points | +8.3 points | 0.0010 (-0.0010 to 0.0030) |

Targeting helps the women's campaign. For the men's campaign the model is not reliably better than picking customers at random.

**Agent** (`qwen2.5:7b-instruct` running locally)

| Questions | Correct |
|---|---|
| Dev set, used to tune the prompt | 28/28 |
| Held-out set | 23/29 (database 12/15, documents 5/7, refusals 6/7) |

Database answers are scored on the data the query returns. Document answers must use the right section and state the key fact. Twenty-nine questions is a small test, so treat it as a rough estimate. An earlier version without document search scored 16/20 held out, on 20 of these questions.

## How it works

```
raw CSVs -> Postgres (raw) -> dbt (staging -> analytics) -> models -> analytics tables
                                                                          |
question -> route -+-> write SQL -> run SQL -> answer <-------------------+
                   |       ^___________| retry once on error
                   +-> search documents -> answer, or "the documents don't say"
                   +-> refuse
```

- **Safety is enforced by the database.** The agent connects as a role that can only `SELECT` from the `analytics` schema, one statement at a time, with a 5-second limit. [`tests/test_sql_guard.py`](tests/test_sql_guard.py) tries 12 ways around it.
- **Document search is small on purpose.** The 19 sections in [`docs/`](docs/) are embedded with `bge-small-en-v1.5` and kept in memory. The agent must say whether the sections contain the answer, and refuses when they don't.
- **The two datasets are never combined.** They describe different people, so the agent is told not to predict e-mail uplift for a telecom customer.

## Data

| Dataset | Rows | Used for |
|---|---|---|
| [IBM Telco Customer Churn](https://github.com/IBM/telco-customer-churn-on-icp4d) | 7,043 | Churn, segments, billing anomalies |
| [Hillstrom MineThatData e-mail experiment](https://blog.minethatdata.com/2008/03/minethatdata-e-mail-analytics-and-data.html) | 64,000 | Uplift |

The Telco data has no dates, so there is no forecasting.

## Run it

Needs macOS with Homebrew, Python 3.12, `brew install postgresql@17 libomp`, and [Ollama](https://ollama.com) with `ollama pull qwen2.5:7b-instruct`.

```bash
make setup
make all      # database, data, dbt models and tests, training, tests
make eval     # score the agent, about 6 minutes on an M4
make serve    # question page on http://localhost:8000
.venv/bin/python -m agents.graph "Which contract type churns most?"
```

Or with Docker (the full setup is not tested yet), keeping Ollama on the host so it can use the GPU:

```bash
docker compose run --rm setup   # once: load data, train models
docker compose up app           # then open http://localhost:8000
```

## Known limits

- The database has no passwords, and the web page has no login or rate limit. Add them before running it anywhere other people can reach.
- Billing anomalies have no labels, so their accuracy is unknown. Treat them as a list to review.

## Not built yet

Live link, BigQuery, fine-tuning, serving benchmarks, monitoring, dashboard.
