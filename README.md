# 📝 Notes API

A fast, fully-dockerised REST API for recording notes — built with **FastAPI**, **PostgreSQL**, and **Docker**.

## Architecture

```
┌─────────────────────────────────────────────┐
│           Docker Bridge: notes_net           │
│                                             │
│  ┌──────────────┐      ┌──────────────────┐ │
│  │  notes_api   │ ───► │    notes_db      │ │
│  │  FastAPI     │      │  PostgreSQL 16   │ │
│  │  port 8000   │      │  port 5432       │ │
│  └──────────────┘      │  (not exposed)   │ │
│                        └──────────────────┘ │
└─────────────────────────────────────────────┘
```

- The **database port is NOT exposed** to the host — only reachable inside the private bridge network.
- The **API** is exposed on `localhost:8000`.

---

## Quick Start

```bash
# 1. Clone and enter the project
git clone <repo-url>
cd notes-app

# 2. Start the stack
docker compose up --build -d

# 3. Check health
curl http://localhost:8000/health

# 4. Open interactive docs
open http://localhost:8000/docs
```

---

## API Endpoints

| Method | Path | Description |
|--------|------|-------------|
| GET | `/` | Health ping |
| GET | `/health` | Health + DB check |
| POST | `/notes` | Create a note |
| GET | `/notes` | List notes (paginated, tag-filterable) |
| GET | `/notes/{id}` | Get a single note |
| PUT | `/notes/{id}` | Update a note (partial) |
| DELETE | `/notes/{id}` | Delete a note |

### Query Parameters for `GET /notes`

| Param | Type | Default | Description |
|-------|------|---------|-------------|
| `skip` | int | 0 | Records to skip |
| `limit` | int | 20 | Max records (1–100) |
| `tag` | str | — | Filter by tag |

### Example Requests

```bash
# Create
curl -X POST http://localhost:8000/notes \
  -H "Content-Type: application/json" \
  -d '{"title": "Meeting notes", "content": "Discussed roadmap", "tag": "work"}'

# List with tag filter
curl "http://localhost:8000/notes?tag=work&limit=10"

# Update
curl -X PUT http://localhost:8000/notes/1 \
  -H "Content-Type: application/json" \
  -d '{"title": "Updated title"}'

# Delete
curl -X DELETE http://localhost:8000/notes/1
```

---

## Running Tests

### Option A — Local (no Docker needed)
```bash
pip install -r requirements.txt
pytest tests/ -v --cov=app --cov-report=term-missing
```

### Option B — Inside Docker (uses SQLite in-memory)
```bash
docker compose --profile test up --build test
```

---

## CI/CD Pipeline (GitHub Actions)

The pipeline in `.github/workflows/ci.yml` has **7 jobs**:

```
lint ──┬── test ──────┬── docker-build ── integration ── deploy-staging
       └── security ──┘
                                              └── notify (on failure)
```

| Job | What it does |
|-----|-------------|
| **lint** | Ruff linting + format check + mypy type checking |
| **test** | pytest with coverage report + JUnit XML upload |
| **security** | Bandit SAST + Safety CVE scan |
| **docker-build** | Builds & pushes image to GHCR with SHA/branch/`latest` tags |
| **integration** | Runs full test suite against a real Postgres service |
| **deploy-staging** | Placeholder deploy step (customise for your platform) |
| **notify** | Slack message on any pipeline failure |

---

## Project Structure

```
notes-app/
├── app/
│   ├── __init__.py
│   ├── main.py          # FastAPI app & routes
│   ├── database.py      # SQLAlchemy engine & session
│   ├── models.py        # ORM models
│   ├── schemas.py       # Pydantic schemas
│   └── crud.py          # DB operations
├── tests/
│   ├── __init__.py
│   └── test_notes.py    # 30+ test cases
├── .github/
│   └── workflows/
│       └── ci.yml       # 7-job CI/CD pipeline
├── Dockerfile           # Multi-stage production image
├── Dockerfile.test      # Test runner image
├── docker-compose.yml   # Full stack + isolated bridge network
├── pytest.ini
├── requirements.txt
├── .env.example
├── .dockerignore
└── .gitignore
```

---

## Environment Variables

| Variable | Default | Description |
|----------|---------|-------------|
| `DATABASE_URL` | `postgresql://notes_user:notes_pass@db:5432/notes_db` | Full Postgres DSN |

---

## Stopping the Stack

```bash
docker compose down          # Stop containers
docker compose down -v       # Stop + remove volumes (wipes DB)
```
