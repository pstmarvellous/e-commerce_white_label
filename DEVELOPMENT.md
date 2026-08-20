# CommerceForge Development Guide

This guide covers local environment setup, testing, formatting, migrations, and developer commands for **CommerceForge**.

---

## 1. Prerequisites

- **Docker & Docker Compose** (Recommended for full stack execution)
- **Python 3.11+** (For local backend development)
- **Node.js 18+ & npm/pnpm** (For local frontend development)
- **PostgreSQL 15+** & **Redis 7+** (If running without Docker)

---

## 2. Quick Start with Docker

```bash
# 1. Clone the repository
git clone <repo-url> commerce-platform
cd commerce-platform

# 2. Set up environment variables
cp .env.example .env

# 3. Build and launch containers
docker-compose -f docker-compose.dev.yml up --build

# 4. In a separate terminal, apply database migrations
docker-compose -f docker-compose.dev.yml exec backend python manage.py migrate

# 5. Create superuser
docker-compose -f docker-compose.dev.yml exec backend python manage.py createsuperuser
```

Services will be available at:
- **Frontend:** `http://localhost:5173`
- **Backend API:** `http://localhost:8000/api/v1/`
- **OpenAPI / Swagger UI:** `http://localhost:8000/api/v1/docs/`
- **Health Check:** `http://localhost:8000/api/v1/health/`

---

## 3. Local Development (Without Docker)

### Backend Setup

```bash
# Navigate to backend directory
cd backend

# Create and activate virtual environment
python -m venv venv
# Linux / macOS:
source venv/bin/activate
# Windows PowerShell:
.\venv\Scripts\Activate.ps1

# Install dependencies
pip install -r requirements/development.txt

# Run migrations
python manage.py migrate --settings=config.settings.development

# Run development server
python manage.py runserver 0.0.0.0:8000 --settings=config.settings.development

# Run Celery worker (separate terminal)
celery -A config worker -l info

# Run Celery beat (separate terminal, optional)
celery -A config beat -l info
```

### Frontend Setup

```bash
# Navigate to frontend directory
cd frontend

# Install dependencies
npm install

# Start Vite dev server
npm run dev
```

---

## 4. Testing & Code Quality

### Backend Quality Commands

```bash
cd backend

# Run Pytest test suite
pytest

# Run tests with coverage
pytest --cov=apps --cov-report=term-missing

# Lint code with Ruff
ruff check .

# Format code with Black / Ruff
black .
ruff format .
```

### Frontend Quality Commands

```bash
cd frontend

# Run TypeScript type check
npm run type-check

# Run ESLint
npm run lint

# Run Unit / Component tests
npm run test
```

---

## 5. Useful Makefile Commands

```bash
make up          # Start all containers
make down        # Stop all containers
make test        # Run both backend and frontend test suites
make migrate     # Apply Django database migrations
make lint        # Run all linters
make format      # Run all code formatters
```
