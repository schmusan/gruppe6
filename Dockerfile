# Deployment-Umgebung für das Dashboard (Serving, LN2, Option A «Analytik»).
#
# Das Image enthält Code, die eingefrorenen Parquet-Daten (Stand 23.10.2026)
# und baut beim Build mit dbt die Datenbank polar.duckdb inklusive aller
# Datenqualitätstests. Schlägt ein dbt-Test fehl, bricht der Build ab: Es wird
# nie ein Dashboard mit ungeprüften Daten ausgeliefert.
# Zur Laufzeit braucht der Container kein Internet und keine Zugangsdaten.
#
# Bauen:    docker build -t polar-dashboard .
# Starten:  docker run --rm -p 8501:8501 polar-dashboard
# Öffnen:   http://localhost:8501

FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    UV_LINK_MODE=copy \
    UV_PYTHON_DOWNLOADS=never \
    UV_PROJECT_ENVIRONMENT=/app/.venv

# Gleiche uv-Version wie lokal, damit uv.lock identisch aufgelöst wird
RUN pip install --no-cache-dir uv==0.11.32

WORKDIR /app

# 1. Abhängigkeiten (eigene Schicht: wird nur neu gebaut, wenn uv.lock ändert)
COPY pyproject.toml uv.lock .python-version ./
RUN uv sync --frozen --no-dev --no-install-project

# 2. Code und eingefrorene Daten (keine Rohdaten, keine Datenbank, siehe .dockerignore)
COPY dbt/ dbt/
COPY data/parquet/ data/parquet/
COPY analysis/ analysis/
COPY dashboard/ dashboard/
COPY .streamlit/ .streamlit/

# 3. Transformation + Tests: erzeugt /app/polar.duckdb
RUN uv run --no-sync --directory dbt dbt build --profiles-dir . \
    && rm -rf dbt/target dbt/logs

# 4. Ohne Root-Rechte ausführen (Security-Undercurrent). Die Dateien gehören
#    root und sind für den Benutzer «app» nur lesbar; das Dashboard öffnet die
#    Datenbank read-only und muss nichts schreiben.
RUN useradd --create-home --uid 10001 app
USER app

EXPOSE 8501
HEALTHCHECK --interval=30s --timeout=5s --start-period=20s \
    CMD python -c "import urllib.request; urllib.request.urlopen('http://localhost:8501/_stcore/health')"

CMD ["uv", "run", "--no-sync", "streamlit", "run", "dashboard/app.py", \
     "--server.address=0.0.0.0", "--server.port=8501", "--server.headless=true"]
