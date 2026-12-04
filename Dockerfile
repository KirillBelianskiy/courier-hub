FROM python:3.12-slim-bookworm

ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
WORKDIR /app

COPY requirements.lock ./
RUN python -m pip install --no-cache-dir --requirement requirements.lock \
    && useradd --system --uid 10001 --no-create-home app

COPY app/ app/
COPY alembic.ini ./
COPY migrations/ migrations/
COPY sql/ sql/
COPY scripts/ scripts/
USER app

EXPOSE 8000
CMD ["python", "-m", "uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
