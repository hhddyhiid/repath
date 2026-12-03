FROM python:3.12-slim

ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    HOST=0.0.0.0 \
    PORT=8000

WORKDIR /app

# Standard library only: no pip install step, no lockfile to drift.
COPY app/ ./app/
COPY data/ ./data/
COPY scripts/ ./scripts/
COPY web/ ./web/
COPY README.md LICENSE ./

# Train at build time so the first request is warm, and start from an empty counter:
# a hosted demo must never inherit somebody else's demo data.
RUN python3 -m app.train && mkdir -p /app/var \
    && useradd --create-home --uid 10001 repath \
    && chown -R repath:repath /app
USER repath

EXPOSE 8000
HEALTHCHECK --interval=30s --timeout=3s --start-period=5s \
    CMD python3 -c "import urllib.request;urllib.request.urlopen('http://127.0.0.1:8000/api/health')"

CMD ["python3", "-m", "app"]
