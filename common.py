"""Database helpers shared by the loader and the models."""
import io
import json
import os
import pathlib

import pandas as pd
import psycopg

ROOT = pathlib.Path(__file__).parent
HOST, PORT = os.environ.get("PGHOST", "localhost"), os.environ.get("PGPORT", "5433")
ADMIN_DSN = f"host={HOST} port={PORT} dbname=retainiq user=postgres"


def read(sql: str) -> pd.DataFrame:
    with psycopg.connect(ADMIN_DSN) as con, con.cursor() as cur:
        cur.execute(sql)
        return pd.DataFrame(cur.fetchall(), columns=[c.name for c in cur.description])


def write_table(df: pd.DataFrame, table: str) -> None:
    """Replace `table` with the contents of df. Table and column names come from our own code."""
    kinds = {"i": "bigint", "f": "double precision", "b": "boolean"}
    cols = ", ".join(f'"{c}" {kinds.get(t.kind, "text")}' for c, t in df.dtypes.items())
    buf = io.StringIO()
    df.to_csv(buf, index=False, header=False)
    with psycopg.connect(ADMIN_DSN) as con, con.cursor() as cur:
        cur.execute(f"drop table if exists {table} cascade")
        cur.execute(f"create table {table} ({cols})")
        with cur.copy(f"copy {table} from stdin with (format csv)") as copy:
            copy.write(buf.getvalue())


def save_metrics(name: str, metrics: dict) -> None:
    (ROOT / "models").mkdir(exist_ok=True)
    (ROOT / "models" / f"{name}.json").write_text(json.dumps(metrics, indent=2) + "\n")
    print(json.dumps(metrics, indent=2))
