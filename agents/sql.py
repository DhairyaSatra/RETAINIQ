"""The only way the agent touches the database.

Safety lives in Postgres, not in prompts or string checks: the retain_reader role can
SELECT from the analytics schema and nothing else (see data/load.py).
"""
import os

import psycopg

READER_DSN = (f"host={os.environ.get('PGHOST', 'localhost')} port={os.environ.get('PGPORT', '5433')} "
              "dbname=retainiq user=retain_reader")
MAX_ROWS = 200


def run_query(sql: str) -> dict:
    with psycopg.connect(READER_DSN) as con, con.cursor() as cur:
        # prepare=True uses the extended protocol, which refuses "a; b" multi-statement strings
        cur.execute(sql, prepare=True)
        if cur.description is None:
            return {"columns": [], "rows": [], "truncated": False}
        rows = cur.fetchmany(MAX_ROWS + 1)
        return {"columns": [c.name for c in cur.description], "rows": rows[:MAX_ROWS],
                "truncated": len(rows) > MAX_ROWS}


def schema_description() -> str:
    """Tables and columns the agent may query, for its prompt."""
    result = run_query("""
        select table_name, string_agg(column_name || ' ' || data_type, ', ' order by ordinal_position)
        from information_schema.columns where table_schema = 'analytics'
        group by table_name order by table_name""")
    return "\n".join(f"analytics.{table}({columns})" for table, columns in result["rows"])
