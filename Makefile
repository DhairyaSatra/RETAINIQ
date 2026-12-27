export LC_ALL = en_US.UTF-8
PG = /opt/homebrew/opt/postgresql@17/bin
PY = .venv/bin/python
DBT = .venv/bin/dbt

setup:
	python3.12 -m venv .venv
	$(PY) -m pip install -q -r requirements.txt

db:  ## create (first time) and start a local Postgres inside .pg/
	test -d .pg || $(PG)/initdb -D .pg -U postgres --auth=trust
	$(PG)/pg_ctl -D .pg status || $(PG)/pg_ctl -D .pg -o "-p 5433 -c listen_addresses=localhost -k ''" -l .pg/server.log -w start
	$(PG)/psql -h localhost -p 5433 -U postgres -tc "select 1 from pg_database where datname='retainiq'" | grep -q 1 || $(PG)/createdb -h localhost -p 5433 -U postgres retainiq

stop:
	$(PG)/pg_ctl -D .pg stop

load:
	$(PY) -m data.load

marts:
	$(DBT) build --project-dir warehouse --profiles-dir warehouse

train: churn segment anomaly uplift  ## independent: make -j4 train

churn segment anomaly uplift:
	$(PY) -m ml.$@

test:
	$(PY) -m pytest -q

serve:  ## question page on http://localhost:8000 (needs Ollama)
	$(PY) -m uvicorn web.api:app --port 8000

eval:  ## score the agent (needs Ollama)
	$(PY) -m agents.evals.run

all:
	$(MAKE) db
	$(MAKE) load
	$(MAKE) marts
	$(MAKE) -j4 train
	$(MAKE) test

.PHONY: setup db stop load marts train churn segment anomaly uplift test serve eval all
