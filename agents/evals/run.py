"""Score the agent: do its query results match the gold results, and does it refuse when it should?

    python -m agents.evals.run          both sets, saved to models/
    python -m agents.evals.run --dev    dev set only, for tuning (faster, not saved)

Database questions are scored on the data the query returns. Document questions must use the right
section and state the key fact.
"""
import json
import sys
import time
from concurrent.futures import ThreadPoolExecutor

import psycopg

from agents import graph
from agents.evals.questions import DEV, TEST, Doc
from agents.sql import run_query
from common import save_metrics


def same(gold, got) -> bool:
    if isinstance(gold, str) or gold is None or isinstance(gold, bool):
        return gold == got
    if got is None or isinstance(got, (str, bool)):
        return False
    gold, got = float(gold), float(got)
    close = lambda a, b: abs(a - b) <= max(0.005 * abs(b), 0.0006)
    # a fraction may legitimately come back as a percentage
    return close(got, gold) or (0 < gold < 1 and close(got, 100 * gold))


def matches(gold_rows, rows) -> bool:
    """Same number of rows, and every gold row's values appear in its own result row. Extra columns are fine."""
    if len(gold_rows) != len(rows):
        return False
    left = [list(r) for r in rows]
    for gold in gold_rows:
        for i, row in enumerate(left):
            spare = list(row)
            for value in gold:
                hit = next((j for j, x in enumerate(spare) if same(value, x)), None)
                if hit is None:
                    break
                spare.pop(hit)
            else:
                left.pop(i)
                break
        else:
            return False
    return True


def score(questions) -> tuple[dict, list]:
    right = {"data": [0, 0], "docs": [0, 0], "refuse": [0, 0]}
    failures = []
    for question, gold in questions:
        try:
            state = graph.ask(question, wording=False)
        except (psycopg.Error, ValueError) as error:  # ValueError: the model returned broken JSON
            state = {"error": str(error)}
        kind = "refuse" if gold is None else "docs" if isinstance(gold, Doc) else "data"
        if gold is None:
            ok = state.get("refused", False)
        elif kind == "docs":
            ok = any(s["title"] == gold.title for s in state.get("sources", [])) and any(
                key.lower() in state["answer"].lower() for key in gold.says)
        else:
            ok = not state.get("error") and "result" in state and matches(run_query(gold)["rows"], state["result"]["rows"])
        right[kind][0] += bool(ok)
        right[kind][1] += 1
        if not ok:
            failures.append({"question": question, "route": state.get("route"), "sql": state.get("sql"), "error": state.get("error"),
                             "answer": state.get("answer")})
    total = sum(r[0] for r in right.values())
    return {"correct": total, "total": len(questions),
            **{kind: f"{r[0]}/{r[1]}" for kind, r in right.items()}}, failures


def main() -> None:
    if "--dev" in sys.argv:
        half = len(DEV) // 2
        with ThreadPoolExecutor(2) as pool:
            for result, failures in pool.map(score, (DEV[:half], DEV[half:])):
                print(json.dumps({**result, "failures": failures}, indent=1))
        return
    report = {"model": graph.MODEL}
    start = time.time()
    with ThreadPoolExecutor(2) as pool:
        (report["dev"], report["dev_failures"]), (report["test"], _) = pool.map(score, (DEV, TEST))
    # test failures are dropped on purpose, so the prompt isn't tuned to them
    report["seconds"] = round(time.time() - start)
    save_metrics("agent_eval_" + graph.MODEL.replace(":", "_"), report)


if __name__ == "__main__":
    main()
