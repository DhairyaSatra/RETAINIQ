"""LangGraph agent: route -> write SQL -> run it (retry once on error) -> answer.

    python -m agents.graph "Which contract type churns most?"
"""
import json
import sys
from typing import TypedDict

import ollama
import psycopg
from langgraph.graph import END, START, StateGraph

from agents.sql import run_query, schema_description

MODEL = "qwen2.5:7b-instruct"
ATTEMPTS = 2

NOTES = """Data notes:
- customers: telecom customers; `churned` is what already happened. contract is 'Month-to-month', 'One year' or 'Two year'. internet_service is 'DSL', 'Fiber optic' or 'No'.
- Churn rate = AVG(churned::int) from customers. segment_profiles only describes segments; use it only for questions about segments.
- churn_scores: model-estimated churn_probability per customer_id. customer_segments maps customer_id to segment_id; segment_profiles summarises each segment.
- email_experiment and uplift_scores are a DIFFERENT population (a retail e-mail test). They have no customer_id. Never join them to the telecom tables.
- email_experiment.arm is 'Mens E-Mail', 'Womens E-Mail' or 'No E-Mail' ('No E-Mail' is the control group). uplift_scores.campaign is 'mens' or 'womens'.
- For any rate or fraction use AVG(flag::int). Dividing two integers in PostgreSQL drops the decimals.
- There are no dates anywhere, so trends over time and forecasts cannot be answered."""


class State(TypedDict, total=False):
    question: str
    schema: str
    sql: str
    result: dict
    error: str
    attempts: int
    answer: str


def chat(system: str, user: str, fields: dict) -> dict:
    """One model call that must return JSON with these fields."""
    response = ollama.chat(
        model=MODEL,
        messages=[{"role": "system", "content": system}, {"role": "user", "content": user}],
        format={"type": "object", "properties": fields, "required": list(fields)},
        options={"temperature": 0, "seed": 42, "num_ctx": 4096},
    )
    return json.loads(response.message.content)


def route(state: State) -> State:
    schema = schema_description()
    out = chat(
        f"Tables:\n{schema}\n{NOTES}\n\n"
        "Decide whether a question can be answered by querying these tables. Answer 'data' if a SELECT query can answer it. Counts, rates, fractions and averages computed from the "
        "columns count as answerable. Answer 'refuse' if the data does not contain it, "
        "or if it asks to change or delete anything. In 'reason', first name the table and columns that would "
        "answer it, if any.",
        state["question"],
        # reason comes first so the model works it out before committing to a route
        {"reason": {"type": "string"}, "route": {"type": "string", "enum": ["data", "refuse"]}},
    )
    if out["route"] == "refuse":
        return {"schema": schema, "answer": f"I can't answer that from this data. {out['reason']}"}
    return {"schema": schema, "attempts": 0, "error": ""}


def write_sql(state: State) -> State:
    retry = f"\nYour previous query:\n{state['sql']}\nfailed with: {state['error']}" if state.get("error") else ""
    out = chat(
        f"Tables:\n{state['schema']}\n{NOTES}\n\n"
        "Write one PostgreSQL SELECT query that answers the question. Always prefix tables with analytics. Return only the columns the question asks for.",
        state["question"] + retry,
        {"sql": {"type": "string"}},
    )
    return {"sql": out["sql"], "attempts": state["attempts"] + 1}


def run_sql(state: State) -> State:
    try:
        return {"result": run_query(state["sql"]), "error": ""}
    except psycopg.Error as error:
        return {"error": str(error).strip()}


def answer(state: State) -> State:
    if state.get("error"):
        return {"answer": f"I couldn't run a query for that: {state['error'].splitlines()[0]}"}
    rows = state["result"]["rows"]
    shown = json.dumps({"columns": state["result"]["columns"], "rows": rows[:20]}, default=str)
    note = f"\n(first 20 of {len(rows)}{'+' if state['result']['truncated'] else ''} rows)" if len(rows) > 20 else ""
    out = chat(
        "Answer the question in one or two sentences using only the numbers in the result. "
        "Always write a full sentence, never a bare number, and name the group each number belongs to. "
        "Do not add causes or advice the result does not show.",
        f"Question: {state['question']}\nResult: {shown}{note}",
        {"answer": {"type": "string"}},
    )
    return {"answer": out["answer"]}


def build():
    graph = StateGraph(State)
    for node in (route, write_sql, run_sql, answer):
        graph.add_node(node.__name__, node)
    graph.add_edge(START, "route")
    graph.add_conditional_edges("route", lambda s: END if s.get("answer") else "write_sql", [END, "write_sql"])
    graph.add_edge("write_sql", "run_sql")
    graph.add_conditional_edges(
        "run_sql", lambda s: "write_sql" if s["error"] and s["attempts"] < ATTEMPTS else "answer",
        ["write_sql", "answer"])
    graph.add_edge("answer", END)
    return graph.compile()


def ask(question: str, wording: bool = True) -> State:
    """wording=False stops once the query has run; the evals score the data, not the sentence."""
    stop = None if wording else ["answer"]
    return build().invoke({"question": question}, interrupt_before=stop)


if __name__ == "__main__":
    state = ask(" ".join(sys.argv[1:]))
    print(state["answer"])
    if state.get("sql"):
        print(f"\nSQL: {state['sql']}")
