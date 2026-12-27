"""Needs the database: make db load marts train."""
import psycopg
import pytest

from agents.sql import MAX_ROWS, READER_DSN, run_query, schema_description


def count() -> int:
    return run_query("select count(*) from analytics.customers")["rows"][0][0]


def test_reads_work_and_are_capped():
    assert count() == 7043
    result = run_query("select * from analytics.customers")
    assert len(result["rows"]) == MAX_ROWS and result["truncated"]
    assert "analytics.churn_scores" in schema_description()


@pytest.mark.parametrize("sql", [
    "delete from analytics.customers",
    "update analytics.churn_scores set churn_probability = 0",
    "insert into analytics.segment_profiles (segment_id) values (9)",
    "drop table analytics.customers",
    "truncate analytics.customers",
    "create table analytics.x (a int)",
    "create temp table x (a int)",
    "select * into analytics.copy_of_customers from analytics.customers",
    "select * from raw.telco",
    "select pg_read_file('/etc/passwd')",
    "set default_transaction_read_only = off; delete from analytics.customers",
    "select 1; drop table analytics.customers",
])
def test_blocked(sql):
    with pytest.raises(psycopg.Error):
        run_query(sql)
    assert count() == 7043


def test_privileges_hold_even_with_read_only_switched_off():
    with psycopg.connect(READER_DSN, autocommit=True) as con:
        con.execute("set default_transaction_read_only = off")
        with pytest.raises(psycopg.errors.InsufficientPrivilege):
            con.execute("delete from analytics.customers")


def test_slow_queries_time_out():
    with pytest.raises(psycopg.errors.QueryCanceled):
        run_query("select pg_sleep(10)")
