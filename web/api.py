"""Web API and question page.

    make serve   then open http://localhost:8000
"""
import logging
import pathlib

import httpx
import psycopg
from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field

from agents import graph
from agents.sql import run_query

app = FastAPI(title="RetainIQ")
log = logging.getLogger("uvicorn.error")
PAGE = pathlib.Path(__file__).parent / "index.html"


class Question(BaseModel):
    question: str = Field(min_length=3, max_length=300)


@app.get("/", include_in_schema=False)
def page():
    return FileResponse(PAGE)


@app.get("/health")
def health():
    try:
        run_query("select 1 from analytics.customers limit 1")
    except psycopg.Error:
        raise HTTPException(503, "The database is not ready.")
    return {"status": "ok"}


# ponytail: no rate limit or login. Add both before putting this on a public address.
@app.post("/ask")
def ask(body: Question):
    try:
        state = graph.ask(body.question)
    except (ConnectionError, httpx.HTTPError, graph.ollama.ResponseError):
        log.exception("language model call failed")
        raise HTTPException(503, "The language model is not available.")
    except ValueError:  # the model returned broken JSON
        log.exception("unreadable model reply")
        raise HTTPException(502, "The language model gave an unreadable reply. Try again.")
    except psycopg.Error:
        log.exception("database failed")
        raise HTTPException(503, "The database is not available.")
    result = state.get("result") or {}
    return {"answer": state["answer"], "refused": state.get("refused", False), "sql": state.get("sql"),
            "columns": result.get("columns", []), "rows": result.get("rows", []),
            "truncated": result.get("truncated", False), "sources": state.get("sources", [])}
