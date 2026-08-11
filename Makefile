.PHONY: up down backend-install backend-format backend-lint backend-test backend-migrate

up:
	docker compose up -d

down:
	docker compose down

backend-install:
	cd backend && poetry install

backend-format:
	cd backend && poetry run black . && poetry run ruff check . --fix

backend-lint:
	cd backend && poetry run ruff check . && poetry run black --check . && poetry run mypy app tests

backend-test:
	cd backend && poetry run pytest

backend-migrate:
	cd backend && poetry run alembic upgrade head
