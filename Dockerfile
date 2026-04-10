FROM python:3.11-slim

ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1

WORKDIR /app

RUN pip install --no-cache-dir --upgrade pip pipenv

COPY Pipfile /app/Pipfile
RUN PIPENV_VENV_IN_PROJECT=0 pipenv install --system --skip-lock

COPY app /app/app
COPY alembic.ini /app/alembic.ini
COPY migrations /app/migrations

# Run migrations then start
CMD ["sh", "-c", "alembic upgrade head && uvicorn app.main:app --host 0.0.0.0 --port 8000"]
