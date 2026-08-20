.PHONY: help up down build logs migrate makemigrations shell test test-backend test-frontend lint format clean

help:
	@echo "Available commands:"
	@echo "  make up               - Start development containers"
	@echo "  make down             - Stop development containers"
	@echo "  make build            - Rebuild all containers"
	@echo "  make logs             - Tail all container logs"
	@echo "  make migrate          - Run Django migrations"
	@echo "  make makemigrations   - Generate Django migrations"
	@echo "  make shell            - Open Django interactive shell"
	@echo "  make test             - Run all test suites (backend + frontend)"
	@echo "  make test-backend     - Run Pytest backend test suite"
	@echo "  make test-frontend    - Run frontend unit tests"
	@echo "  make lint             - Run linters (Ruff, ESLint)"
	@echo "  make format           - Run formatters (Black, Prettier)"
	@echo "  make clean            - Clean temporary files and caches"

up:
	docker-compose -f docker-compose.dev.yml up -d

down:
	docker-compose -f docker-compose.dev.yml down

build:
	docker-compose -f docker-compose.dev.yml build

logs:
	docker-compose -f docker-compose.dev.yml logs -f

migrate:
	docker-compose -f docker-compose.dev.yml exec backend python manage.py migrate --settings=config.settings.development

makemigrations:
	docker-compose -f docker-compose.dev.yml exec backend python manage.py makemigrations --settings=config.settings.development

shell:
	docker-compose -f docker-compose.dev.yml exec backend python manage.py shell --settings=config.settings.development

test: test-backend test-frontend

test-backend:
	docker-compose -f docker-compose.dev.yml exec backend pytest

test-frontend:
	docker-compose -f docker-compose.dev.yml exec frontend npm run test

lint:
	docker-compose -f docker-compose.dev.yml exec backend ruff check .
	docker-compose -f docker-compose.dev.yml exec frontend npm run lint

format:
	docker-compose -f docker-compose.dev.yml exec backend black .
	docker-compose -f docker-compose.dev.yml exec backend ruff format .
	docker-compose -f docker-compose.dev.yml exec frontend npm run format

clean:
	find . -type d -name "__pycache__" -exec rm -rf {} +
	find . -type f -name "*.pyc" -delete
	find . -type d -name ".pytest_cache" -exec rm -rf {} +
	find . -type d -name "dist" -exec rm -rf {} +
