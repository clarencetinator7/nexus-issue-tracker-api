# Issue Tracker API — Technical Documentation

## Overview

A REST API for issue/bug tracking built with FastAPI. This project is designed as an architectural reference, covering the patterns you will carry into real production work.

**Goal:** Understand FastAPI's ecosystem — routing, dependency injection, async ORM, JWT auth, Alembic migrations — in a realistic, domain-structured codebase.

---

## Tech Stack

| Package | Role | .NET Core Analogy |
|---|---|---|
| `fastapi` | Web framework | ASP.NET Core |
| `uvicorn` | ASGI server (runs the app) | Kestrel |
| `sqlalchemy[asyncio]` 2.0 | Async ORM | EF Core |
| `aioodbc` | Async SQL Server ODBC driver | Microsoft.Data.SqlClient |
| `alembic` | Database migration tool | EF Core Migrations |
| `pydantic-settings` | Typed config from `.env` | `IOptions<T>` + `appsettings.json` |
| `python-jose[cryptography]` | JWT creation and validation | `System.IdentityModel.Tokens.Jwt` |
| `passlib[bcrypt]` | Password hashing | `BCrypt.Net` |
| `python-multipart` | Required for OAuth2 form parsing | — |

---

## Prerequisites

Before starting, ensure the following are installed on your machine:

- **Python 3.12+**
- **Docker Desktop** (for the SQL Server container)
- **Microsoft ODBC Driver 18 for SQL Server** — required by `aioodbc`
  - Windows: download from Microsoft's site, run the installer
  - After install, verify with: `odbcconf /Q` and check for `ODBC Driver 18 for SQL Server`

---

## Project Structure

```
issue-tracker-api/
├── app/
│   ├── main.py                     # App factory, lifespan, router registration, CORS
│   ├── core/
│   │   ├── config.py               # Typed settings via pydantic-settings
│   │   ├── database.py             # Async engine, session factory, get_db dependency
│   │   ├── security.py             # JWT create/decode, bcrypt hash/verify
│   │   ├── exceptions.py           # Custom exception classes + global handlers
│   │   └── pagination.py           # Reusable PageParams dependency + Page[T] response
│   ├── shared/
│   │   └── base_model.py           # SQLAlchemy declarative Base + TimestampMixin
│   └── domains/
│       ├── auth/
│       │   ├── router.py
│       │   ├── schemas.py
│       │   └── service.py
│       ├── users/
│       │   ├── models.py
│       │   ├── schemas.py
│       │   ├── repository.py
│       │   ├── service.py
│       │   └── router.py
│       ├── projects/
│       │   ├── models.py
│       │   ├── schemas.py
│       │   ├── repository.py
│       │   ├── service.py
│       │   ├── dependencies.py     # require_project_member, require_project_admin
│       │   └── router.py
│       ├── issues/
│       │   ├── models.py
│       │   ├── enums.py            # IssueStatus, IssuePriority, IssueType
│       │   ├── schemas.py
│       │   ├── repository.py
│       │   ├── service.py
│       │   └── router.py
│       └── comments/
│           ├── models.py
│           ├── schemas.py
│           ├── repository.py
│           ├── service.py
│           └── router.py
├── alembic/
│   ├── env.py                      # Async-aware Alembic config
│   ├── script.py.mako
│   └── versions/
├── tests/
│   ├── conftest.py
│   └── domains/
├── docker-compose.yml
├── Dockerfile
├── alembic.ini
├── requirements.txt
├── .env.example
└── .gitignore
```

---

## Database Models

### User
```
id              INT           PK, auto-increment
email           VARCHAR(255)  UNIQUE, NOT NULL
username        VARCHAR(100)  UNIQUE, NOT NULL
hashed_password VARCHAR(255)  NOT NULL
full_name       VARCHAR(255)  nullable
is_active       BIT           default TRUE
is_superuser    BIT           default FALSE
created_at      DATETIME2     server default now()
updated_at      DATETIME2     server default now(), auto-update
```

### Project
```
id          INT           PK
name        VARCHAR(255)  NOT NULL
key         VARCHAR(10)   NOT NULL, UNIQUE — short code like "IMP" or "BUG"
description VARCHAR(MAX)  nullable
owner_id    INT           FK → users.id
created_at  DATETIME2
updated_at  DATETIME2
```

### ProjectMember  *(composite PK)*
```
project_id  INT          FK → projects.id
user_id     INT          FK → users.id
role        VARCHAR(20)  ENUM: owner | admin | member | viewer
joined_at   DATETIME2    server default now()
```

### Issue
```
id           INT           PK
issue_number INT           NOT NULL — sequential per project (1, 2, 3…)
title        VARCHAR(255)  NOT NULL
description  VARCHAR(MAX)  nullable
status       VARCHAR(20)   ENUM: open | in_progress | in_review | resolved | closed
priority     VARCHAR(20)   ENUM: low | medium | high | critical
issue_type   VARCHAR(20)   ENUM: bug | feature | task | improvement
project_id   INT           FK → projects.id
reporter_id  INT           FK → users.id
assignee_id  INT           FK → users.id, nullable
resolved_at  DATETIME2     nullable
created_at   DATETIME2
updated_at   DATETIME2
```

### Label
```
id         INT           PK
name       VARCHAR(100)  NOT NULL
color      CHAR(7)       NOT NULL — hex color e.g. "#FF5733"
project_id INT           FK → projects.id
```

### IssueLabel  *(association table, composite PK)*
```
issue_id  INT  FK → issues.id
label_id  INT  FK → labels.id
```

### Comment
```
id         INT          PK
content    VARCHAR(MAX) NOT NULL
issue_id   INT          FK → issues.id
author_id  INT          FK → users.id
created_at DATETIME2
updated_at DATETIME2
```

### Relationships Diagram
```
User ──< ProjectMember >── Project
User ──< Issue (reporter)
User ──< Issue (assignee, nullable)
User ──< Comment

Project ──< Issue
Project ──< Label

Issue ──< IssueLabel >── Label
Issue ──< Comment
```

---

## API Endpoint Reference

### Health
| Method | Path | Description |
|---|---|---|
| GET | `/health` | Returns `{"status": "ok"}` |

### Auth — `/api/v1/auth`
| Method | Path | Auth | Description |
|---|---|---|---|
| POST | `/register` | — | Create a new user account |
| POST | `/token` | — | Login with email + password, returns `access_token` + `refresh_token` |
| POST | `/refresh` | Refresh token | Exchange refresh token for a new access token |
| GET | `/me` | Bearer | Get the currently authenticated user |

### Users — `/api/v1/users`
| Method | Path | Auth | Description |
|---|---|---|---|
| GET | `/` | Bearer (superuser) | List all users |
| GET | `/{user_id}` | Bearer | Get user by ID |
| PATCH | `/{user_id}` | Bearer (self/superuser) | Update profile fields |
| DELETE | `/{user_id}` | Bearer (superuser) | Deactivate a user |

### Projects — `/api/v1/projects`
| Method | Path | Auth | Description |
|---|---|---|---|
| POST | `/` | Bearer | Create project (caller becomes owner) |
| GET | `/` | Bearer | List projects the current user belongs to |
| GET | `/{project_id}` | Bearer + member | Get project details |
| PATCH | `/{project_id}` | Bearer + admin | Update project |
| DELETE | `/{project_id}` | Bearer + owner | Delete project |
| GET | `/{project_id}/members` | Bearer + member | List all members and roles |
| POST | `/{project_id}/members` | Bearer + admin | Invite a user to the project |
| PATCH | `/{project_id}/members/{user_id}` | Bearer + admin | Change a member's role |
| DELETE | `/{project_id}/members/{user_id}` | Bearer + admin | Remove a member |

### Labels — nested under `/api/v1/projects/{project_id}`
| Method | Path | Auth | Description |
|---|---|---|---|
| GET | `/labels` | Bearer + member | List project labels |
| POST | `/labels` | Bearer + admin | Create a label |
| PATCH | `/labels/{label_id}` | Bearer + admin | Update a label |
| DELETE | `/labels/{label_id}` | Bearer + admin | Delete a label |

### Issues — `/api/v1/projects/{project_id}/issues`
| Method | Path | Auth | Description |
|---|---|---|---|
| POST | `/` | Bearer + member | Create issue (auto-increments `issue_number`) |
| GET | `/` | Bearer + member | List issues; supports `?status=`, `?priority=`, `?assignee_id=`, `?search=`, `?sort_by=`, `?sort_dir=`, `?skip=`, `?limit=` |
| GET | `/{issue_id}` | Bearer + member | Get issue detail with labels |
| PATCH | `/{issue_id}` | Bearer + member | Update any issue field |
| DELETE | `/{issue_id}` | Bearer + member/admin | Delete issue (reporter or admin) |
| POST | `/{issue_id}/labels/{label_id}` | Bearer + member | Attach a label to the issue |
| DELETE | `/{issue_id}/labels/{label_id}` | Bearer + member | Detach a label from the issue |

### Comments — `/api/v1/issues/{issue_id}/comments`
| Method | Path | Auth | Description |
|---|---|---|---|
| GET | `/` | Bearer + member | List paginated comments |
| POST | `/` | Bearer + member | Add a comment |
| PATCH | `/{comment_id}` | Bearer (author) | Edit your own comment |
| DELETE | `/{comment_id}` | Bearer (author/admin) | Delete a comment |

---

## FastAPI Concepts Reference

This section maps each FastAPI concept to where it appears in the project and how to think about it coming from .NET Core.

### 1. APIRouter
```python
# domains/issues/router.py
from fastapi import APIRouter

router = APIRouter()

@router.get("/{issue_id}")
async def get_issue(issue_id: int): ...
```
- Equivalent to a Controller in .NET Core
- Each domain has its own `router` instance
- Registered in `main.py` with a prefix and tags:
  ```python
  app.include_router(issues_router, prefix="/api/v1/projects/{project_id}/issues", tags=["Issues"])
  ```

### 2. Dependency Injection with `Depends`
```python
from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncSession
from app.core.database import get_db

@router.get("/issues")
async def list_issues(session: AsyncSession = Depends(get_db)):
    ...
```
- `Depends(fn)` calls `fn` before executing the route, and passes the result in
- You can chain dependencies: `get_db` → `get_current_user` → `require_project_member`
- Equivalent to constructor injection in .NET Core services
- Dependencies declared in `core/database.py`, `core/security.py`, and per-domain `dependencies.py`

### 3. Pydantic Schemas (Request / Response separation)
```python
# domains/issues/schemas.py
from pydantic import BaseModel, ConfigDict, Field

class IssueCreate(BaseModel):          # Request — what the client sends
    title: str = Field(..., min_length=1, max_length=255)
    description: str | None = None
    priority: str = "medium"

class IssueResponse(BaseModel):        # Response — what the API returns
    model_config = ConfigDict(from_attributes=True)  # Allows reading from ORM objects
    id: int
    title: str
    issue_number: int
    status: str
```
- Keep `*Create`, `*Update`, and `*Response` as separate classes
- `from_attributes=True` is what makes Pydantic read SQLAlchemy ORM objects directly
- `*Update` schemas should have all fields as `Optional` (partial updates)

### 4. SQLAlchemy 2.0 Async ORM
```python
# domains/issues/models.py
from sqlalchemy import String, ForeignKey
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.shared.base_model import Base, TimestampMixin

class Issue(Base, TimestampMixin):
    __tablename__ = "issues"

    id: Mapped[int] = mapped_column(primary_key=True)
    title: Mapped[str] = mapped_column(String(255))
    assignee_id: Mapped[int | None] = mapped_column(ForeignKey("users.id"), nullable=True)

    assignee: Mapped["User | None"] = relationship("User", foreign_keys=[assignee_id])
```
```python
# In a repository/service
from sqlalchemy import select
from sqlalchemy.orm import selectinload

stmt = select(Issue).where(Issue.id == issue_id).options(selectinload(Issue.assignee))
result = await session.execute(stmt)
issue = result.scalar_one_or_none()
```
- **Always use `selectinload()` for relationships** in async context — lazy loading does not work with async SQLAlchemy
- `scalar_one_or_none()` → returns the object or `None` (never raises on empty)
- `session.add(obj)` → `await session.flush()` to get the generated ID without committing

### 5. JWT Authentication
```python
# core/security.py — create tokens
def create_access_token(user_id: int) -> str: ...
def create_refresh_token(user_id: int) -> str: ...
def decode_token(token: str) -> dict: ...

# domains/auth/service.py — dependency that validates Bearer token
async def get_current_user(
    token: str = Depends(OAuth2PasswordBearer(tokenUrl="/api/v1/auth/token")),
    session: AsyncSession = Depends(get_db),
) -> User:
    payload = decode_token(token)
    user_id = int(payload["sub"])
    user = await user_repository.get_by_id(session, user_id)
    if not user or not user.is_active:
        raise UnauthorizedError()
    return user
```
- The login endpoint (`POST /auth/token`) must accept `application/x-www-form-urlencoded` (OAuth2 standard) — use `OAuth2PasswordRequestForm`
- `OAuth2PasswordBearer` tells FastAPI where the login endpoint is, which powers the Swagger "Authorize" button

### 6. Custom Exceptions + Global Handlers
```python
# core/exceptions.py
class NotFoundError(AppError):
    status_code = 404
    detail = "Resource not found."

# Register in main.py
@app.exception_handler(AppError)
async def app_error_handler(request, exc: AppError):
    return JSONResponse(status_code=exc.status_code, content={"detail": exc.detail})
```
- Raise domain errors (`raise NotFoundError("Issue not found")`) anywhere in your service/repository
- FastAPI catches them via the registered handler and returns the right HTTP status automatically

### 7. Pagination as a Dependency
```python
# core/pagination.py
class PageParams:
    def __init__(self, skip: int = 0, limit: int = 20, sort_by: str = "created_at", sort_dir: str = "desc"):
        ...

# In a router
@router.get("/", response_model=Page[IssueResponse])
async def list_issues(params: PageParams = Depends()):
    issues, total = await issue_service.list(session, params)
    return Page(total=total, skip=params.skip, limit=params.limit, items=issues)
```
- `Depends()` with no argument tells FastAPI to instantiate the class using query parameters
- `Page[T]` is a generic Pydantic model: `{"total": 42, "skip": 0, "limit": 20, "items": [...]}`

### 8. Lifespan Events
```python
# main.py
from contextlib import asynccontextmanager

@asynccontextmanager
async def lifespan(app: FastAPI):
    # startup: verify DB connection
    async with engine.connect() as conn:
        await conn.execute(text("SELECT 1"))
    yield
    # shutdown: release connection pool
    await engine.dispose()

app = FastAPI(lifespan=lifespan)
```
- Replaces the older `@app.on_event("startup")` / `@app.on_event("shutdown")` decorators

### 9. Middleware (CORS)
```python
from fastapi.middleware.cors import CORSMiddleware

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
```

---

## Docker — SQL Server Container

The `docker-compose.yml` at the repo root starts a SQL Server 2022 Developer Edition container.

```bash
# Start the container
docker compose up -d

# Check it's healthy
docker compose ps

# Connect with sqlcmd (inside the container)
docker exec -it issue-tracker-db /opt/mssql-tools18/bin/sqlcmd \
  -S localhost -U sa -P "YourStrong!Passw0rd" -No

# Create the database (run once)
CREATE DATABASE IssueTrackerDb;
GO
```

---

## Alembic — Async Migrations

```bash
# Initialize (use the async template)
alembic init -t async alembic

# After editing alembic/env.py to import your models and settings:

# Auto-generate a migration from your ORM models
alembic revision --autogenerate -m "initial schema"

# Apply migrations
alembic upgrade head

# Roll back one step
alembic downgrade -1
```

**Key change in `alembic/env.py`:** Import your `Base` from `app.shared.base_model` and import all domain models so Alembic can see the tables during `autogenerate`. Also wire in `settings.database_url` as the connection string.

---

## Running the API

```bash
# Development (auto-reload on file changes)
uvicorn app.main:app --reload

# API is at:     http://localhost:8000
# Swagger UI:    http://localhost:8000/docs
# ReDoc:         http://localhost:8000/redoc
```
