# Nexus — Technical Specification

> **Purpose of this document:** Reference guide for the Nexus Issue Tracker API. Covers architecture decisions, data models, endpoint contracts, auth flow, and environment setup. Written for a developer familiar with .NET Core who is learning FastAPI.

---

## Table of Contents

1. [Overview](#1-overview)
2. [FastAPI vs ASP.NET Core — Key Analogies](#2-fastapi-vs-aspnet-core--key-analogies)
3. [Architecture: Domain-Based Structure](#3-architecture-domain-based-structure)
4. [Tech Stack](#4-tech-stack)
5. [Project Structure](#5-project-structure)
6. [Core FastAPI Concepts](#6-core-fastapi-concepts)
7. [Data Models](#7-data-models)
8. [API Reference](#8-api-reference)
9. [Authentication Flow](#9-authentication-flow)
10. [Database Setup](#10-database-setup)
11. [Environment Configuration](#11-environment-configuration)

---

## 1. Overview

**Nexus** is a RESTful Issue Tracker API built with FastAPI and SQL Server. It allows teams to:
- Register and authenticate users via JWT
- Create projects and manage their members
- Create, assign, and transition issues within projects
- Comment on issues

**Tagline:** *"One place for every issue that matters."*

The project is intentionally minimal. Its purpose is to serve as a concrete, runnable reference for FastAPI architecture — covering routing, dependency injection, Pydantic schemas, ORM integration, JWT auth, and testing in a cohesive, real-world structure.

---

## 2. FastAPI vs ASP.NET Core — Key Analogies

For context, here is how FastAPI concepts map to what you already know from .NET:

| ASP.NET Core | FastAPI Equivalent | Notes |
|---|---|---|
| `Controller` / `[ApiController]` | `APIRouter` | Each domain has its own router |
| DTO / Record | `BaseModel` (Pydantic) | Used for request validation + response serialization |
| `[FromBody]`, `[FromQuery]`, `[FromRoute]` | Inferred by FastAPI | Body = Pydantic model param; query = plain param; path = `{name}` in route |
| `IServiceCollection` / constructor injection | `Depends()` | Declare a dependency by type annotation |
| `DbContext` (EF Core) | `Session` (SQLAlchemy) | Injected per request via `Depends(get_db)` |
| EF Core migrations (`dotnet ef migrations add`) | Alembic (`alembic revision --autogenerate`) | Tracks schema changes in version files |
| `IOptions<T>` / `appsettings.json` | `pydantic-settings` `BaseSettings` | Reads from `.env` file and environment variables |
| `[Authorize]` attribute | `Depends(get_current_user)` | Any route that declares this dependency is protected |
| `IActionResult` / `ActionResult<T>` | `response_model=` on route decorator | FastAPI serializes the return value automatically |
| `app.UseMiddleware<T>()` | `app.add_middleware(...)` | Same concept, slightly different syntax |
| Swagger / NSwag | Built-in at `/docs` | FastAPI generates OpenAPI 3.x from your code automatically |

> **Key difference:** In FastAPI, there is no separate service registration step. Dependencies are declared inline via `Depends()` on function parameters.

---

## 3. Architecture: Domain-Based Structure

### Why Domain-Based (Django-Style)?

The alternative is a **layer-based** structure (`models/`, `routers/`, `schemas/`). It looks tidy at first but breaks down as the project grows — adding a new feature means touching four separate directories.

Domain-based groups **everything related to a concept together**:

```
issues/
├── models.py    ← ORM model
├── schemas.py   ← Pydantic DTOs
├── router.py    ← endpoints
└── service.py   ← business logic
```

When you work on issues, you work in `issues/`. This is the same philosophy behind .NET feature folders or vertical slice architecture.

### Module Roles

| File | Role | .NET Analogy |
|---|---|---|
| `router.py` | Route definitions, HTTP method + path + response model | Controller |
| `models.py` | SQLAlchemy ORM class, maps to a DB table | Entity class |
| `schemas.py` | Pydantic models for request bodies and response shapes | DTOs / Records |
| `service.py` | Business logic, calls into SQLAlchemy session | Service layer / Repository |

### Shared Files

| File | Role |
|---|---|
| `main.py` | App factory — creates FastAPI instance, registers routers, sets up middleware, lifespan |
| `config.py` | `Settings` class reads `.env` — single source of truth for all config values |
| `database.py` | SQLAlchemy engine + `SessionLocal` + `Base` declarative base |
| `dependencies.py` | Shared `Depends` functions: `get_db()`, `get_current_user()` |
| `exceptions.py` | Custom exception classes and `@app.exception_handler` registrations |

---

## 4. Tech Stack

### FastAPI `0.115+`
The web framework. Handles routing, request parsing, response serialization, and auto-generates OpenAPI docs. Built on **Starlette** (ASGI) and **Pydantic** (validation).

### SQLAlchemy `2.0` (sync)
ORM for database access. Uses a `Session` object per request (injected via `Depends`). Sync mode was chosen over async because:
- pyodbc (the SQL Server driver) is inherently synchronous
- Async wrappers add complexity without teaching new FastAPI concepts
- The FastAPI patterns (routing, DI, schemas) are identical in sync vs async

### Alembic
Database migration tool for SQLAlchemy. Generates Python migration scripts that can be applied (`upgrade`) or rolled back (`downgrade`). Configured in `alembic.ini`.

### pyodbc
Low-level SQL Server ODBC driver for Python. SQLAlchemy uses it under the hood via the `mssql+pyodbc` dialect.

### pydantic-settings `2.x`
Reads configuration from `.env` files and environment variables into a typed `BaseSettings` class. Replaces manual `os.getenv()` calls.

### python-jose `3.x` with cryptography
JWT token creation and verification. Used in `auth/utils.py` to sign and decode access/refresh tokens.

### passlib `1.7` with bcrypt
Password hashing. `CryptContext` handles hashing (`hash()`) and verification (`verify()`). Never store plain passwords.

### pytest + httpx
Testing stack. `httpx.AsyncClient` (or `TestClient`) sends requests to a FastAPI app in-process without a real server. FastAPI's `app.dependency_overrides` allows swapping `get_db` with a test database session.

### Docker Compose
Runs SQL Server 2022 Express on port 1433 locally. No SQL Server installation required on the host beyond the ODBC driver.

---

## 5. Project Structure

```
nexus/
│
├── app/                          # All application code
│   ├── __init__.py
│   ├── main.py                   # FastAPI app factory
│   ├── config.py                 # pydantic-settings Settings class
│   ├── database.py               # Engine, SessionLocal, Base
│   ├── dependencies.py           # get_db(), get_current_user()
│   ├── exceptions.py             # NexusException + handlers
│   │
│   ├── auth/
│   │   ├── __init__.py
│   │   ├── router.py             # POST /auth/register, /login, /refresh, GET /auth/me
│   │   ├── schemas.py            # LoginRequest, RegisterRequest, TokenResponse, TokenPair
│   │   ├── service.py            # authenticate_user(), create_token_pair()
│   │   └── utils.py              # JWT encode/decode, bcrypt hash/verify
│   │
│   ├── users/
│   │   ├── __init__.py
│   │   ├── router.py             # GET /users/{id}, PATCH /users/me
│   │   ├── models.py             # User SQLAlchemy model
│   │   ├── schemas.py            # UserCreate, UserRead, UserUpdate, UserPublic
│   │   └── service.py            # get_user_by_id(), get_user_by_email(), update_user()
│   │
│   ├── projects/
│   │   ├── __init__.py
│   │   ├── router.py             # Project CRUD + member endpoints
│   │   ├── models.py             # Project, ProjectMember models + RoleEnum
│   │   ├── schemas.py            # ProjectCreate, ProjectRead, MemberAdd, MemberRead
│   │   └── service.py            # CRUD + require_owner() guard + membership logic
│   │
│   ├── issues/
│   │   ├── __init__.py
│   │   ├── router.py             # Issue CRUD + /assign + /status
│   │   ├── models.py             # Issue model + StatusEnum, PriorityEnum, TypeEnum
│   │   ├── schemas.py            # IssueCreate, IssueRead, IssueUpdate, AssignRequest, StatusUpdate
│   │   └── service.py            # CRUD + next_issue_number() + transition_status()
│   │
│   └── comments/
│       ├── __init__.py
│       ├── router.py             # Comment CRUD
│       ├── models.py             # Comment model
│       ├── schemas.py            # CommentCreate, CommentRead, CommentUpdate
│       └── service.py            # CRUD + owner-only edit/delete checks
│
├── migrations/
│   ├── env.py                    # Alembic config — imports Base, uses DATABASE_URL
│   └── versions/                 # Generated migration scripts live here
│
├── tests/
│   ├── conftest.py               # TestClient, in-memory DB session fixture, auth helpers
│   ├── test_auth.py              # register, login, me, refresh
│   ├── test_projects.py          # CRUD + membership
│   ├── test_issues.py            # CRUD + assign + status
│   └── test_comments.py          # CRUD + edit/delete permissions
│
├── docs/
│   ├── technical-spec.md         # This file
│   └── tasks.md                  # Build checklist
│
├── docker-compose.yml            # SQL Server 2022 Express
├── .env.example                  # Template for .env
├── alembic.ini                   # Alembic configuration
├── requirements.txt              # Python dependencies
└── .gitignore
```

---

## 6. Core FastAPI Concepts

### APIRouter
Each domain declares an `APIRouter`. In `main.py`, all routers are included with a common prefix:

```python
# app/main.py
from app.auth.router import router as auth_router
app.include_router(auth_router, prefix="/api/v1/auth", tags=["auth"])
```

```python
# app/auth/router.py
from fastapi import APIRouter
router = APIRouter()

@router.post("/login", response_model=TokenPair)
def login(payload: LoginRequest, db: Session = Depends(get_db)):
    ...
```

### Pydantic Schemas (Request / Response)
Pydantic v2 models define the shape of incoming requests and outgoing responses. FastAPI validates and serializes them automatically.

```python
class IssueCreate(BaseModel):
    title: str
    description: str | None = None
    priority: PriorityEnum = PriorityEnum.MEDIUM
    type: TypeEnum = TypeEnum.TASK

class IssueRead(BaseModel):
    id: uuid.UUID
    number: int
    title: str
    status: StatusEnum
    priority: PriorityEnum
    type: TypeEnum
    reporter_id: uuid.UUID
    assignee_id: uuid.UUID | None
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)  # allows ORM → schema conversion
```

> `from_attributes=True` is the Pydantic v2 equivalent of `orm_mode = True` from v1. It lets you do `IssueRead.model_validate(orm_instance)`.

### Dependency Injection with `Depends`
`Depends()` is how FastAPI handles DI. It calls a function and injects its return value into the route.

```python
# app/dependencies.py
def get_db() -> Generator[Session, None, None]:
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

def get_current_user(
    token: str = Depends(oauth2_scheme),
    db: Session = Depends(get_db),
) -> User:
    payload = verify_token(token)
    user = get_user_by_id(db, payload["sub"])
    if not user or not user.is_active:
        raise HTTPException(status_code=401, detail="Invalid credentials")
    return user
```

Any route that declares `current_user: User = Depends(get_current_user)` is automatically protected.

### Response Models
The `response_model=` parameter on a route decorator controls what gets serialized back to the client. Fields not in the schema are stripped automatically — this is how you prevent `hashed_password` from leaking.

```python
@router.get("/{user_id}", response_model=UserPublic)
def get_user(user_id: uuid.UUID, db: Session = Depends(get_db)):
    return get_user_by_id(db, user_id)  # returns User ORM instance; FastAPI serializes it
```

### Lifespan Events
Replaces the deprecated `@app.on_event("startup")`. Use for DB connection checks, creating tables, loading caches.

```python
from contextlib import asynccontextmanager

@asynccontextmanager
async def lifespan(app: FastAPI):
    # startup
    Base.metadata.create_all(bind=engine)
    yield
    # shutdown (if needed)

app = FastAPI(lifespan=lifespan)
```

---

## 7. Data Models

### SQLAlchemy Base Pattern
All models inherit from a shared `Base`:

```python
# app/database.py
from sqlalchemy.orm import DeclarativeBase

class Base(DeclarativeBase):
    pass
```

A `TimestampMixin` is useful to avoid repeating `created_at` / `updated_at` on every model:

```python
class TimestampMixin:
    created_at: Mapped[datetime] = mapped_column(default=func.now())
    updated_at: Mapped[datetime] = mapped_column(default=func.now(), onupdate=func.now())
```

---

### User

```python
# app/users/models.py
class User(Base, TimestampMixin):
    __tablename__ = "users"

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    email: Mapped[str] = mapped_column(String(255), unique=True, index=True)
    username: Mapped[str] = mapped_column(String(50), unique=True, index=True)
    hashed_password: Mapped[str] = mapped_column(String(255))
    full_name: Mapped[str] = mapped_column(String(100))
    is_active: Mapped[bool] = mapped_column(default=True)
```

**Relationships:** One user can own many projects, be a member of many projects, report many issues, be assigned many issues, and write many comments.

---

### Project

```python
# app/projects/models.py
class Project(Base, TimestampMixin):
    __tablename__ = "projects"

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    name: Mapped[str] = mapped_column(String(100))
    key: Mapped[str] = mapped_column(String(10), unique=True)   # e.g. "NXS", "BACKEND"
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    owner_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id"))
```

> The `key` field is the short uppercase code used to prefix issue numbers (e.g. `NXS-1`). It must be unique across all projects.

---

### ProjectMember

```python
class RoleEnum(str, enum.Enum):
    OWNER = "OWNER"
    MEMBER = "MEMBER"

class ProjectMember(Base):
    __tablename__ = "project_members"

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    project_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("projects.id"))
    user_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id"))
    role: Mapped[RoleEnum] = mapped_column(SQLEnum(RoleEnum), default=RoleEnum.MEMBER)
    joined_at: Mapped[datetime] = mapped_column(default=func.now())

    __table_args__ = (UniqueConstraint("project_id", "user_id"),)
```

---

### Issue

```python
class StatusEnum(str, enum.Enum):
    OPEN = "OPEN"
    IN_PROGRESS = "IN_PROGRESS"
    RESOLVED = "RESOLVED"
    CLOSED = "CLOSED"

class PriorityEnum(str, enum.Enum):
    LOW = "LOW"
    MEDIUM = "MEDIUM"
    HIGH = "HIGH"
    CRITICAL = "CRITICAL"

class TypeEnum(str, enum.Enum):
    BUG = "BUG"
    TASK = "TASK"
    FEATURE = "FEATURE"
    IMPROVEMENT = "IMPROVEMENT"

class Issue(Base, TimestampMixin):
    __tablename__ = "issues"

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    number: Mapped[int] = mapped_column()               # per-project sequence
    title: Mapped[str] = mapped_column(String(255))
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    status: Mapped[StatusEnum] = mapped_column(SQLEnum(StatusEnum), default=StatusEnum.OPEN)
    priority: Mapped[PriorityEnum] = mapped_column(SQLEnum(PriorityEnum), default=PriorityEnum.MEDIUM)
    type: Mapped[TypeEnum] = mapped_column(SQLEnum(TypeEnum), default=TypeEnum.TASK)
    project_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("projects.id"))
    reporter_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id"))
    assignee_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("users.id"), nullable=True)
    resolved_at: Mapped[datetime | None] = mapped_column(nullable=True)

    __table_args__ = (UniqueConstraint("project_id", "number"),)
```

> `number` is **not** a global auto-increment. It's the next integer within a given project. `next_issue_number(db, project_id)` in `issues/service.py` handles this by querying `MAX(number)` and adding 1.

---

### Comment

```python
class Comment(Base, TimestampMixin):
    __tablename__ = "comments"

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    content: Mapped[str] = mapped_column(Text)
    issue_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("issues.id"))
    author_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id"))
```

---

## 8. API Reference

Base URL: `http://localhost:8000/api/v1`

All protected routes require `Authorization: Bearer <access_token>` header.

---

### Auth — `/auth`

#### `POST /auth/register`
Register a new user account.

**Request body:**
```json
{
  "email": "user@example.com",
  "username": "jsmith",
  "full_name": "John Smith",
  "password": "SecurePass123!"
}
```

**Response `201`:**
```json
{
  "id": "uuid",
  "email": "user@example.com",
  "username": "jsmith",
  "full_name": "John Smith",
  "is_active": true,
  "created_at": "2024-01-01T00:00:00Z"
}
```

**Errors:** `409` if email or username is taken.

---

#### `POST /auth/login`
Authenticate and receive a token pair.

**Request body:**
```json
{
  "email": "user@example.com",
  "password": "SecurePass123!"
}
```

**Response `200`:**
```json
{
  "access_token": "eyJ...",
  "refresh_token": "eyJ...",
  "token_type": "bearer"
}
```

**Errors:** `401` for invalid credentials.

---

#### `POST /auth/refresh`
Exchange a refresh token for a new access token.

**Request body:**
```json
{ "refresh_token": "eyJ..." }
```

**Response `200`:**
```json
{
  "access_token": "eyJ...",
  "token_type": "bearer"
}
```

---

#### `GET /auth/me` 🔒
Return the profile of the currently authenticated user.

**Response `200`:** Same shape as register response.

---

### Users — `/users`

#### `GET /users/{user_id}` 🔒
Get the public profile of any user.

**Response `200`:**
```json
{
  "id": "uuid",
  "username": "jsmith",
  "full_name": "John Smith"
}
```

---

#### `PATCH /users/me` 🔒
Update your own profile.

**Request body (all fields optional):**
```json
{
  "full_name": "John M. Smith",
  "username": "johnsmith"
}
```

**Response `200`:** Full `UserRead` schema.

---

### Projects — `/projects`

#### `GET /projects` 🔒
List all projects the current user is a member of.

**Response `200`:** Array of `ProjectRead`.

---

#### `POST /projects` 🔒
Create a new project. Creator is automatically added as OWNER.

**Request body:**
```json
{
  "name": "Backend Rewrite",
  "key": "BKD",
  "description": "Migrate from .NET to FastAPI"
}
```

**Response `201`:** `ProjectRead`.

**Errors:** `409` if `key` is already taken.

---

#### `GET /projects/{project_id}` 🔒
Get project details. Must be a member.

---

#### `PATCH /projects/{project_id}` 🔒
Update project name or description. Owner only.

---

#### `DELETE /projects/{project_id}` 🔒
Delete project and all associated data. Owner only.

**Response `204`**

---

#### `GET /projects/{project_id}/members` 🔒
List all members and their roles. Must be a member.

**Response `200`:** Array of `MemberRead` `{ user_id, username, full_name, role, joined_at }`.

---

#### `POST /projects/{project_id}/members` 🔒
Add a user to the project by email. Owner only.

**Request body:**
```json
{ "email": "newmember@example.com", "role": "MEMBER" }
```

**Errors:** `404` if user not found, `409` if already a member.

---

#### `DELETE /projects/{project_id}/members/{user_id}` 🔒
Remove a member. Owner only. Cannot remove self if only owner.

**Response `204`**

---

### Issues — `/projects/{project_id}/issues`

#### `GET /projects/{project_id}/issues` 🔒
List issues. Supports filtering and pagination.

**Query parameters:**
| Param | Type | Description |
|---|---|---|
| `status` | `OPEN \| IN_PROGRESS \| RESOLVED \| CLOSED` | Filter by status |
| `priority` | `LOW \| MEDIUM \| HIGH \| CRITICAL` | Filter by priority |
| `type` | `BUG \| TASK \| FEATURE \| IMPROVEMENT` | Filter by type |
| `assignee_id` | UUID | Filter by assignee |
| `page` | int (default: 1) | Page number |
| `size` | int (default: 20, max: 100) | Items per page |

**Response `200`:**
```json
{
  "items": [...],
  "total": 42,
  "page": 1,
  "size": 20,
  "pages": 3
}
```

---

#### `POST /projects/{project_id}/issues` 🔒
Create an issue. Reporter is set to current user. Number is auto-assigned.

**Request body:**
```json
{
  "title": "Login page crashes on mobile",
  "description": "Steps to reproduce...",
  "priority": "HIGH",
  "type": "BUG"
}
```

**Response `201`:** Full `IssueRead` including `number` (e.g. `NXS-3`).

---

#### `GET /projects/{project_id}/issues/{issue_id}` 🔒
Get full issue detail.

---

#### `PATCH /projects/{project_id}/issues/{issue_id}` 🔒
Update title, description, priority, or type. Reporter or project owner only.

---

#### `DELETE /projects/{project_id}/issues/{issue_id}` 🔒
Delete issue and its comments. Reporter or project owner only.

**Response `204`**

---

#### `PATCH /projects/{project_id}/issues/{issue_id}/assign` 🔒
Assign or unassign an issue. Any project member.

**Request body:**
```json
{ "assignee_id": "uuid-of-member" }
```
Send `null` for `assignee_id` to unassign.

---

#### `PATCH /projects/{project_id}/issues/{issue_id}/status` 🔒
Transition the issue status. Any project member.

**Request body:**
```json
{ "status": "IN_PROGRESS" }
```

`resolved_at` is set automatically when status becomes `RESOLVED` or `CLOSED`.

---

### Comments — `/projects/{project_id}/issues/{issue_id}/comments`

#### `GET .../comments` 🔒
List comments on an issue, oldest first.

**Response `200`:** Array of `CommentRead` `{ id, content, author_id, author_username, created_at, updated_at }`.

---

#### `POST .../comments` 🔒
Add a comment. Author is set to current user.

**Request body:**
```json
{ "content": "Confirmed this on iOS 17." }
```

**Response `201`:** `CommentRead`.

---

#### `PATCH .../comments/{comment_id}` 🔒
Edit a comment. Author only.

**Request body:**
```json
{ "content": "Updated content." }
```

---

#### `DELETE .../comments/{comment_id}` 🔒
Delete a comment. Author or project owner.

**Response `204`**

---

## 9. Authentication Flow

Nexus uses **JWT (JSON Web Tokens)** with two token types:

### Token Types
| Token | Lifetime | Purpose |
|---|---|---|
| Access token | 30 minutes | Authenticates API requests (in `Authorization` header) |
| Refresh token | 7 days | Obtains a new access token without re-entering credentials |

### JWT Payload Structure
```json
{
  "sub": "user-uuid-here",
  "type": "access",
  "exp": 1700000000
}
```

`type` distinguishes access from refresh tokens — the refresh endpoint should reject access tokens and vice versa.

### Auth Flow Sequence

```
Client                            Nexus API
  |                                   |
  |-- POST /auth/login ------------->|
  |                                   | 1. Look up user by email
  |                                   | 2. Verify password with bcrypt
  |                                   | 3. Create access_token (exp: 30m)
  |                                   | 4. Create refresh_token (exp: 7d)
  |<-- { access_token, refresh_token }|
  |                                   |
  |-- GET /api/v1/auth/me ---------->|
  |   Authorization: Bearer <access> |
  |                                   | 1. Extract token from header
  |                                   | 2. Decode + verify signature
  |                                   | 3. Check exp, check type == "access"
  |                                   | 4. Load User from DB by sub (user id)
  |<-- { user profile } -------------|
  |                                   |
  |   (30 minutes later...)           |
  |                                   |
  |-- POST /auth/refresh ----------->|
  |   { refresh_token: "eyJ..." }    |
  |                                   | 1. Decode + verify refresh token
  |                                   | 2. Check type == "refresh"
  |                                   | 3. Issue new access token
  |<-- { access_token } -------------|
```

### Password Hashing
`passlib` with bcrypt is used. Never store or log plain passwords.

```python
from passlib.context import CryptContext
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

def hash_password(plain: str) -> str:
    return pwd_context.hash(plain)

def verify_password(plain: str, hashed: str) -> bool:
    return pwd_context.verify(plain, hashed)
```

---

## 10. Database Setup

### Docker Compose — SQL Server 2022

```yaml
# docker-compose.yml
services:
  sqlserver:
    image: mcr.microsoft.com/mssql/server:2022-latest
    environment:
      ACCEPT_EULA: "Y"
      MSSQL_SA_PASSWORD: "YourPassword123!"
      MSSQL_PID: "Express"
    ports:
      - "1433:1433"
    volumes:
      - sqlserver_data:/var/opt/mssql

volumes:
  sqlserver_data:
```

Start with: `docker compose up -d`

### Creating the Database
The Docker container starts with only the `master` database. You need to create `nexus` manually once:

```bash
docker exec -it <container_name> /opt/mssql-tools18/bin/sqlcmd \
  -S localhost -U sa -P "YourPassword123!" -No \
  -Q "CREATE DATABASE nexus"
```

### ODBC Driver (Windows Host)
Install **Microsoft ODBC Driver 18 for SQL Server** from:
https://learn.microsoft.com/en-us/sql/connect/odbc/download-odbc-driver-for-sql-server

Verify installation: `odbcad32.exe` → Drivers tab → look for "ODBC Driver 18 for SQL Server"

### Connection String Format
```
mssql+pyodbc://sa:YourPassword123!@localhost:1433/nexus?driver=ODBC+Driver+18+for+SQL+Server&TrustServerCertificate=yes
```

`TrustServerCertificate=yes` is needed for local dev because the container uses a self-signed certificate.

---

## 11. Environment Configuration

All configuration is read from a `.env` file at the project root via `pydantic-settings`.

### `.env.example`
```ini
# Database
DATABASE_URL=mssql+pyodbc://sa:YourPassword123!@localhost:1433/nexus?driver=ODBC+Driver+18+for+SQL+Server&TrustServerCertificate=yes

# JWT
SECRET_KEY=change-this-to-a-random-32-char-string
ALGORITHM=HS256
ACCESS_TOKEN_EXPIRE_MINUTES=30
REFRESH_TOKEN_EXPIRE_DAYS=7

# App
APP_NAME=Nexus
DEBUG=true
```

### Settings Class Pattern
```python
# app/config.py
from pydantic_settings import BaseSettings, SettingsConfigDict

class Settings(BaseSettings):
    DATABASE_URL: str
    SECRET_KEY: str
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30
    REFRESH_TOKEN_EXPIRE_DAYS: int = 7
    APP_NAME: str = "Nexus"
    DEBUG: bool = False

    model_config = SettingsConfigDict(env_file=".env", case_sensitive=True)

settings = Settings()
```

Access anywhere: `from app.config import settings` then `settings.SECRET_KEY`.

> Generate a secure `SECRET_KEY` with: `python -c "import secrets; print(secrets.token_hex(32))"`
