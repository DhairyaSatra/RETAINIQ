FROM python:3.12-slim AS app
WORKDIR /app
ENV PYTHONUNBUFFERED=1 FASTEMBED_CACHE_PATH=/opt/embedder
COPY requirements-app.txt .
RUN pip install --no-cache-dir -r requirements-app.txt
# download the search model now so the container starts without internet
RUN python -c "from fastembed import TextEmbedding; TextEmbedding('BAAI/bge-small-en-v1.5')"
COPY agents agents
COPY docs docs
COPY web web
RUN useradd app && chown -R app /opt/embedder
USER app
EXPOSE 8000
CMD ["uvicorn", "web.api:app", "--host", "0.0.0.0", "--port", "8000"]

# loads the data and trains the models, then exits
FROM python:3.12-slim AS setup
WORKDIR /app
RUN apt-get update && apt-get install -y --no-install-recommends make libgomp1 && rm -rf /var/lib/apt/lists/*
COPY requirements-app.txt requirements.txt ./
RUN pip install --no-cache-dir -r requirements.txt
COPY . .
CMD ["sh", "-c", "make load marts PY=python DBT=dbt && make -j4 train PY=python"]
