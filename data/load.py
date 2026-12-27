"""Download the two public datasets, load them into the raw schema, create the read-only role."""
import urllib.request

import pandas as pd
import psycopg

from common import ADMIN_DSN, ROOT, write_table

SOURCES = {
    "telco": "https://raw.githubusercontent.com/IBM/telco-customer-churn-on-icp4d/master/data/Telco-Customer-Churn.csv",
    # Kevin Hillstrom's MineThatData e-mail experiment: 64,000 customers, randomised into 3 arms.
    "hillstrom": "http://www.minethatdata.com/Kevin_Hillstrom_MineThatData_E-MailAnalytics_DataMiningChallenge_2008.03.20.csv",
}
ROWS = {"telco": 7043, "hillstrom": 64000}  # catches a truncated or swapped download

# The agent connects as retain_reader. It can SELECT from analytics and nothing else.
SETUP = """
do $$ begin
  if not exists (select from pg_roles where rolname = 'retain_reader') then
    create role retain_reader login;
  end if;
end $$;
alter role retain_reader set default_transaction_read_only = on;
alter role retain_reader set statement_timeout = '5s';
revoke temporary on database retainiq from public;
create schema if not exists raw;
create schema if not exists analytics;
grant usage on schema analytics to retain_reader;
grant select on all tables in schema analytics to retain_reader;
alter default privileges in schema analytics grant select on tables to retain_reader;
"""


def main() -> None:
    with psycopg.connect(ADMIN_DSN) as con:
        con.execute(SETUP)
    for name, url in SOURCES.items():
        path = ROOT / "data" / f"{name}.csv"
        if not path.exists():
            urllib.request.urlretrieve(url, path)
        df = pd.read_csv(path, dtype=str, keep_default_na=False)
        if len(df) != ROWS[name]:
            raise SystemExit(f"{path}: expected {ROWS[name]} rows, got {len(df)}")
        df.columns = df.columns.str.lower()
        write_table(df, f"raw.{name}")
        print(f"raw.{name}: {len(df)} rows")


if __name__ == "__main__":
    main()
