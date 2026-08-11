# HELIX Backend

Production backend foundation for the HELIX Business Genome Intelligence Platform.

## Stack

- Python 3.13
- FastAPI
- SQLAlchemy 2.0
- Alembic
- PostgreSQL with pgvector
- Redis
- Pydantic v2
- JWT authentication
- Poetry
- Pytest

## Local Development

```bash
poetry install
cp .env.example .env
docker compose up -d db redis
poetry run alembic upgrade head
poetry run uvicorn app.main:app --reload
```

## Quality Gates

```bash
poetry run ruff check .
poetry run black --check .
poetry run mypy app tests
poetry run pytest
```
