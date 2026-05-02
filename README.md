# TaskAPI — Scalable REST API with JWT Auth & RBAC

> FastAPI · PostgreSQL · JWT · Role-Based Access · CRUD Tasks · Docker

---

## 📁 Project Structure

```
taskapi/
├── app/
│   ├── main.py                  # FastAPI app, CORS, startup
│   ├── core/
│   │   ├── config.py            # Pydantic settings (env vars)
│   │   └── security.py         # JWT encode/decode, bcrypt
│   ├── db/
│   │   └── session.py          # SQLAlchemy engine + get_db
│   ├── models/
│   │   └── models.py           # User, Task ORM models + enums
│   ├── schemas/
│   │   └── schemas.py          # Pydantic v2 request/response models
│   └── api/
│       ├── deps.py             # Auth dependencies (get_current_user)
│       └── v1/
│           ├── router.py       # Aggregate all v1 routes
│           └── endpoints/
│               ├── auth.py     # Register, Login, /me, Admin user mgmt
│               └── tasks.py    # Full CRUD + filtering + RBAC
├── frontend/
│   └── index.html              # Single-file React-less frontend
├── tests/
│   └── test_api.py             # Pytest integration tests
├── Dockerfile
├── docker-compose.yml
├── requirements.txt
├── .env.example
└── README.md
```

---

## 🚀 Quick Start

### Option A — Docker (Recommended)
```bash
git clone <your-repo>
cd taskapi
docker-compose up --build
```
API → http://localhost:8000  
Docs → http://localhost:8000/docs

### Option B — Local
```bash
# 1. Create virtual environment
python -m venv venv && source venv/bin/activate

# 2. Install dependencies
pip install -r requirements.txt

# 3. Configure environment
cp .env.example .env
# Edit .env: set DATABASE_URL and a strong SECRET_KEY

# 4. Start a PostgreSQL database (or use SQLite for dev)
# Then run:
uvicorn app.main:app --reload
```

### Frontend
Open `frontend/index.html` in a browser (no build step needed).  
Make sure the API is running on `http://localhost:8000`.

---

## 🔐 Authentication Flow

```
POST /api/v1/auth/register   →  Create user (hashed password)
POST /api/v1/auth/login      →  Returns JWT access token
GET  /api/v1/auth/me         →  Protected: current user profile
```

Add the token as a header for protected routes:
```
Authorization: Bearer <token>
```

Tokens expire in 30 minutes (configurable via `ACCESS_TOKEN_EXPIRE_MINUTES`).

---

## 👥 Role-Based Access

| Endpoint | user | admin |
|---|---|---|
| `POST /tasks/` | ✅ own | ✅ any |
| `GET /tasks/` | ✅ own | ✅ all |
| `PUT/DELETE /tasks/:id` | ✅ own only | ✅ any |
| `GET /auth/users` | ❌ | ✅ |
| `PATCH /auth/users/:id/deactivate` | ❌ | ✅ |
| `GET /tasks/admin/all` | ❌ | ✅ |

To make a user admin, set `role = 'admin'` directly in the DB.

---

## 📋 Task API

| Method | Endpoint | Description |
|---|---|---|
| POST | `/api/v1/tasks/` | Create task |
| GET | `/api/v1/tasks/` | List tasks (filter: `?status=todo&priority=high`) |
| GET | `/api/v1/tasks/{id}` | Get single task |
| PUT | `/api/v1/tasks/{id}` | Update task |
| DELETE | `/api/v1/tasks/{id}` | Delete task |

### Task fields
- `title` (required, max 200 chars)
- `description` (optional)
- `status`: `todo` | `in_progress` | `done`
- `priority`: `low` | `medium` | `high`
- `due_date` (ISO datetime, optional)

---

## 🧪 Running Tests

```bash
pip install pytest httpx
pytest tests/ -v
```

Tests use an in-memory SQLite DB — no real Postgres needed.

---

## 🔒 Security Practices

| Practice | Implementation |
|---|---|
| Password hashing | `bcrypt` via `passlib` |
| JWT signing | `python-jose` with HS256 |
| Token expiry | Configurable (default 30 min) |
| Input validation | Pydantic v2 validators |
| Ownership checks | User can only access their own tasks |
| CORS | Configured, restrict origins in production |
| HTTP-only tokens | Frontend stores in localStorage (use httpOnly cookies in prod) |

---

## 📐 Database Schema

```sql
-- Users
CREATE TABLE users (
  id            SERIAL PRIMARY KEY,
  email         VARCHAR(255) UNIQUE NOT NULL,
  username      VARCHAR(100) UNIQUE NOT NULL,
  hashed_password VARCHAR(255) NOT NULL,
  role          ENUM('user','admin') DEFAULT 'user',
  is_active     BOOLEAN DEFAULT TRUE,
  created_at    TIMESTAMP DEFAULT NOW()
);

-- Tasks
CREATE TABLE tasks (
  id          SERIAL PRIMARY KEY,
  title       VARCHAR(200) NOT NULL,
  description TEXT,
  status      ENUM('todo','in_progress','done') DEFAULT 'todo',
  priority    ENUM('low','medium','high') DEFAULT 'medium',
  due_date    TIMESTAMP,
  owner_id    INTEGER REFERENCES users(id) ON DELETE CASCADE,
  created_at  TIMESTAMP DEFAULT NOW(),
  updated_at  TIMESTAMP DEFAULT NOW()
);
```

---

## 📊 API Documentation

- **Swagger UI**: http://localhost:8000/docs  
- **ReDoc**: http://localhost:8000/redoc  
- **Postman**: Import `postman_collection.json` (see below)

---

## 📦 Postman Collection (Quick Copy)

Import this JSON into Postman:

```json
{
  "info": { "name": "TaskAPI", "schema": "https://schema.getpostman.com/json/collection/v2.1.0/collection.json" },
  "variable": [{ "key": "base", "value": "http://localhost:8000/api/v1" }, { "key": "token", "value": "" }],
  "item": [
    { "name": "Register", "request": { "method": "POST", "url": "{{base}}/auth/register", "header": [{"key":"Content-Type","value":"application/json"}], "body": { "mode": "raw", "raw": "{\"email\":\"test@example.com\",\"username\":\"testuser\",\"password\":\"Secret123\"}" } } },
    { "name": "Login",    "request": { "method": "POST", "url": "{{base}}/auth/login", "header": [{"key":"Content-Type","value":"application/json"}], "body": { "mode": "raw", "raw": "{\"email\":\"test@example.com\",\"password\":\"Secret123\"}" } } },
    { "name": "Get Me",   "request": { "method": "GET", "url": "{{base}}/auth/me", "header": [{"key":"Authorization","value":"Bearer {{token}}"}] } },
    { "name": "Create Task", "request": { "method": "POST", "url": "{{base}}/tasks/", "header": [{"key":"Authorization","value":"Bearer {{token}}"},{"key":"Content-Type","value":"application/json"}], "body": { "mode": "raw", "raw": "{\"title\":\"My First Task\",\"priority\":\"high\",\"status\":\"todo\"}" } } },
    { "name": "List Tasks",  "request": { "method": "GET", "url": "{{base}}/tasks/", "header": [{"key":"Authorization","value":"Bearer {{token}}"}] } },
    { "name": "Update Task", "request": { "method": "PUT", "url": "{{base}}/tasks/1", "header": [{"key":"Authorization","value":"Bearer {{token}}"},{"key":"Content-Type","value":"application/json"}], "body": { "mode": "raw", "raw": "{\"status\":\"done\"}" } } },
    { "name": "Delete Task", "request": { "method": "DELETE", "url": "{{base}}/tasks/1", "header": [{"key":"Authorization","value":"Bearer {{token}}"}] } }
  ]
}
```

---

## 📈 Scalability Note

### Current Architecture
Single FastAPI service + PostgreSQL + optional Redis.

### Path to Scale

**Horizontal Scaling**  
FastAPI is stateless — run multiple instances behind an Nginx/HAProxy load balancer. All session state lives in the JWT (no server-side sessions).

**Database**  
- Add read replicas for query-heavy workloads  
- Use SQLAlchemy connection pooling (already configured with `pool_pre_ping`)  
- Partition the `tasks` table by `owner_id` at scale

**Caching (Redis)**  
Cache `/auth/me` responses and task list queries. Invalidate on mutations.  
Add with `fastapi-cache2`:
```python
@cache(expire=60)
async def get_tasks(): ...
```

**Microservices**  
Split into: `auth-service`, `task-service`, `notification-service`.  
Communicate via REST or message queue (RabbitMQ/Kafka).

**Async**  
Switch to `asyncpg` + async SQLAlchemy for non-blocking I/O under high concurrency.

**Deployment**  
- Docker Compose → Kubernetes (k8s) for auto-scaling  
- Use GitHub Actions CI/CD  
- Health endpoint `/health` ready for k8s liveness probes

---

## 🛠 Tech Stack

| Layer | Technology |
|---|---|
| Backend | Python 3.11 + FastAPI |
| Database | PostgreSQL 16 (SQLAlchemy ORM) |
| Auth | JWT (python-jose) + bcrypt (passlib) |
| Validation | Pydantic v2 |
| Docs | Swagger UI (built-in) |
| Frontend | Vanilla JS + HTML/CSS |
| Container | Docker + Docker Compose |
| Testing | Pytest + FastAPI TestClient |
