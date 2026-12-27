"""The model is replaced with canned replies, so these run without Ollama."""
import pytest
from fastapi.testclient import TestClient

from agents import graph
from web.api import app

client = TestClient(app)


def replies(monkeypatch, *answers):
    queue = iter(answers)
    monkeypatch.setattr(graph, "chat", lambda *args: next(queue))


def test_page_and_health():
    assert "RetainIQ" in client.get("/").text
    assert client.get("/health").json() == {"status": "ok"}


def test_database_question(monkeypatch):
    replies(monkeypatch, {"reason": "", "route": "data"}, {"sql": "select count(*) from analytics.customers"},
            {"answer": "There are 7,043 customers."})
    body = client.post("/ask", json={"question": "How many customers?"}).json()
    assert body["rows"] == [[7043]] and body["answer"] == "There are 7,043 customers." and not body["refused"]


def test_bad_sql_is_retried_once_then_reported(monkeypatch):
    replies(monkeypatch, {"reason": "", "route": "data"}, {"sql": "delete from analytics.customers"},
            {"sql": "drop table analytics.customers"})
    body = client.post("/ask", json={"question": "Remove everyone"}).json()
    assert "couldn't run" in body["answer"] and body["rows"] == []


def test_document_question(monkeypatch):
    replies(monkeypatch, {"reason": "", "route": "docs"}, {"explanation": "K-means.", "answered": "yes"})
    body = client.post("/ask", json={"question": "How are the segments made?"}).json()
    assert body["answer"] == "K-means." and body["sources"][0]["title"] == "How segments are made"


def test_document_question_without_an_answer_is_refused(monkeypatch):
    replies(monkeypatch, {"reason": "", "route": "docs"}, {"explanation": "Made up.", "answered": "no"})
    body = client.post("/ask", json={"question": "What did training cost?"}).json()
    assert body["refused"] and "Made up" not in body["answer"]


@pytest.mark.parametrize("question", ["", "a" * 301])
def test_rejects_bad_input(question):
    assert client.post("/ask", json={"question": question}).status_code == 422


def test_model_down(monkeypatch):
    def down(*args):
        raise ConnectionError
    monkeypatch.setattr(graph, "chat", down)
    assert client.post("/ask", json={"question": "How many customers?"}).status_code == 503
