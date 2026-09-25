# RetainIQ — Agentic Customer Retention Intelligence Platform

> **Framing note:** "RetainIQ" is an internal codename for a *hypothetical* company. This is a personal portfolio project, not a real shipped product or the work of any employer.

**Status:** 🚧 Planning / pre-build. No modules are implemented yet, and no results are reported yet (see [Results policy](#results-policy)).

---

## What it is

A subscription/e-commerce business wants to know:

1. **Who** is about to churn,
2. **Why** they are churning,
3. **What** actually works to retain them, and
4. whether a non-technical stakeholder can **just ask** the system a question and get a grounded answer.

RetainIQ answers these questions with a **classical-ML core** (churn, segmentation, anomaly detection, forecasting, causal uplift) wrapped in an **agentic layer**. The agentic layer takes natural-language questions, gives answers grounded in retrieved documents (RAG), and drafts an executive memo. Everything runs on real public data, with guardrails that stop the agent from making things up.

## Datasets

| Dataset | Source | Used for |
|---|---|---|
| Telco Customer Churn | IBM / Kaggle | Churn model, segmentation, anomaly detection |
| Marketing A/B Testing | Kaggle (ad-exposed vs. control group, real conversion outcomes) | Causal inference / uplift modeling |

The Telco dataset has no treatment/control structure, so it is **not** used for causal claims. The A/B dataset is used because it has a real control group. No treatment effects are simulated or fabricated anywhere in this project.

## Architecture at a glance

```
             ┌─────────────────────────────────────────────┐
  User  ───▶ │  FastAPI  ──▶  LangGraph Supervisor Agent    │
             │                 ├─ Data Agent (text-to-SQL)  │──▶ Postgres marts (read-only)
             │                 ├─ Insights Agent (RAG)      │──▶ Milvus + Qwen2.5-3B
             │                 ├─ Strategy Agent            │──▶ Churn / segment / uplift models
             │                 └─ Report Agent (exec memo)  │
             └─────────────────────────────────────────────┘
  BigQuery (raw) ──dbt──▶ marts ──sync──▶ Postgres ──▶ ML models, BI dashboards, Excel
```

## Tech stack

| Layer | Choice |
|---|---|
| Warehouse | BigQuery Sandbox |
| Transformations | dbt-core |
| Serving datastore | PostgreSQL |
| Classical ML | XGBoost / LightGBM, scikit-learn, Optuna |
| Forecasting | Prophet or statsmodels SARIMA |
| Causal inference | EconML or CausalML (uplift modeling) |
| LLM | Qwen2.5-3B-Instruct |
| Fine-tuning | LoRA / PEFT, 4-bit (bitsandbytes), Colab/Kaggle T4 |
| LLM serving | llama.cpp (GGUF) or vLLM |
| Agent orchestration | LangGraph |
| Vector DB | Milvus |
| API | FastAPI |
| Containers / orchestration | Docker Compose, minikube |
| CI/CD | GitHub Actions |
| Monitoring | Evidently AI (drift), Prometheus + Grafana (service metrics) |
| BI | Power BI Desktop or Tableau Public; Excel |

## Modules

| # | Module | Summary |
|---|---|---|
| 1 | **Warehouse & Transformation** | Load datasets into BigQuery; dbt staging → intermediate → marts; sync marts to Postgres. |
| 2 | **Classical ML Core** | Churn model (boosting + Optuna, stratified CV, ROC-AUC, calibration); RFM segmentation; Isolation Forest anomaly detection; Prophet/SARIMA forecasting; versioned model registry. |
| 3 | **Causal Inference** | Uplift modeling on the A/B dataset; heterogeneous treatment effects by segment; exposed to the agent as a tool. |
| 4 | **Agentic Layer (LangGraph)** | Supervisor + Data / Insights / Strategy / Report agents. Text-to-SQL is schema-validated and read-only; writes and DDL are blocked at the connection level. Includes an agent eval set that scores groundedness and correctness. |
| 5 | **RAG** | Sentence-transformer embeddings in Milvus → top-k retrieval → Qwen2.5-3B generation, with an abstention path when the retrieved context is not enough. |
| 6 | **Fine-Tuning** | LoRA/PEFT fine-tune of Qwen2.5-3B for churn-driver explanations or retention copy; outputs compared before and after fine-tuning on a held-out prompt set. |
| 7 | **Serving & Inference Optimization** | llama.cpp or vLLM serving; tokens/sec, memory, and latency benchmarked across quantization levels. |
| 8 | **MLOps & Deployment** | Docker Compose, minikube manifests, GitHub Actions (lint → test → build → push → deploy), Evidently + Grafana/Prometheus monitoring. |
| 9 | **BI & Spreadsheet Layer** | Power BI/Tableau dashboard over the marts; Excel workbook with pivot tables and a what-if model. |

## Planned repo structure

```
retainiq/
├── warehouse/          # dbt project (staging → intermediate → marts)
├── ml/
│   ├── churn/          # boosting model + Optuna tuning
│   ├── segmentation/
│   ├── anomaly/
│   ├── forecasting/
│   └── causal/         # uplift modeling
├── agents/
│   ├── graph.py        # LangGraph supervisor + sub-agents
│   ├── tools/          # tool schemas (SQL, model calls, RAG retrieval)
│   └── evals/          # agent eval harness
├── rag/
│   ├── embed_index.py  # Milvus indexing
│   └── generate.py     # retrieval + generation loop
├── finetune/
│   ├── lora_train.py
│   └── eval_before_after.py
├── serving/
│   ├── api/            # FastAPI app
│   └── llm_server/     # llama.cpp / vLLM config + benchmarks
├── infra/
│   ├── docker-compose.yml
│   ├── k8s/            # minikube manifests
│   └── .github/workflows/
├── monitoring/         # Evidently + Grafana/Prometheus configs
└── bi/                 # Power BI / Tableau files, Excel workbook
```

## Roadmap

- [ ] **Phase 1 — Foundation:** Module 1
- [ ] **Phase 2 — Classical ML core:** Modules 2 & 3
- [ ] **Phase 3 — Agentic layer:** Modules 4 & 5
- [ ] **Phase 4 — Fine-tuning:** Module 6
- [ ] **Phase 5 — Serving & MLOps:** Modules 7 & 8
- [ ] **Phase 6 — BI layer:** Module 9

The phases set the build order. They are not deadlines, and quality comes before speed.

## Open decisions

- LangGraph topology: how many hops, and when the supervisor stops or loops again.
- Fine-tuning eval set: hand-written, or drawn from held-out real examples.
- llama.cpp vs. vLLM: to be decided at Module 7, based on the free-tier compute available then.
- minikube: run locally, or in a free cloud shell / Codespaces.

## Results policy

**No number is reported in this repo unless it can be traced to an actual run, log, or saved output.** If a metric can't be reproduced, the technique can still be described, but the number is left out.
