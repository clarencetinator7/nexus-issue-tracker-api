# Issue Tracker API — Implementation Task List

Work through these tasks in order. Each task builds on the previous one. When you get stuck, refer to `TECHNICAL.md` or ask for help.

Use `[ ]` checkboxes to track your own progress.

---

## Task 1 — Environment Setup

**Goal:** Python virtual environment running, dependencies installed, `.env` configured.

- [x] Create and activate a virtual environment
  ```bash
  python -m venv .venv
  .venv\Scripts\activate   # Windows
  ```
- [x] Install dependencies
  ```bash
  pip install -r requirements.txt
  ```
- [x] Copy `.env.example` to `.env` and fill in `SECRET_KEY`
  - Generate a key: `python -c "import secrets; print(secrets.token_hex(32))"`
- [x] Verify ODBC Driver 18 is installed: open ODBC Data Source Administrator → System DSN, look for "ODBC Driver 18 for SQL Server" in the drivers list

**When done:** `python -c "import fastapi, sqlalchemy, aioodbc"` should not raise any errors.

---

## Task 2 — Docker + SQL Server

**Goal:** SQL Server container running and the `IssueTrackerDb` database created.

- [x] Start the container
  ```bash
  docker compose up -d
  ```
- [x] Wait ~30 seconds for SQL Server to be ready, then check health
  ```bash
  docker compose ps
  ```
- [x] Create the database (run inside the container)
  ```bash
  docker exec -it issue-tracker-db /opt/mssql-tools18/bin/sqlcmd \
    -S localhost -U sa -P "YourStrong!Passw0rd" -No \
    -Q "CREATE DATABASE IssueTrackerDb;"
  ```
- [x] Update `DATABASE_URL` in your `.env` to point at `localhost:1433`

**When done:** You can connect to SQL Server from your machine (try Azure Data Studio or the `sqlcmd` command above with a `SELECT 1`).

---

## Task 3 — Shared Base Model

**Goal:** Create the SQLAlchemy `Base` class and a `TimestampMixin` that all ORM models will reuse.

**Files to create:**

- `app/__init__.py` (empty)
- `app/shared/__init__.py` (empty)
- `app/shared/base_model.py`

**What to implement in `base_model.py`:**

- Import `DeclarativeBase` from `sqlalchemy.orm` and subclass it as `Base`
- Create a `TimestampMixin` class with `created_at` and `updated_at` columns
  - Use `Mapped[datetime]` with `mapped_column(DateTime(timezone=True))`
  - `created_at`: `server_default=func.now()`
  - `updated_at`: `server_default=func.now()`, `onupdate=...`

**FastAPI pattern:** `DeclarativeBase` is the SQLAlchemy 2.0 way to define the base class. All ORM models inherit from `Base`. The mixin gives every table timestamps without repeating the columns.

---

## Task 4 — Core Module

**Goal:** The infrastructure every domain will use.

**Files to create:**

- `app/core/__init__.py` (empty)
- `app/core/config.py`
- `app/core/database.py`
- `app/core/security.py`
- `app/core/exceptions.py`
- `app/core/pagination.py`

### 4a — `config.py`

- Subclass `BaseSettings` from `pydantic_settings`
- Declare fields: `database_url`, `secret_key`, `algorithm`, `access_token_expire_minutes`, `refresh_token_expire_days`, `app_name`, `debug`, `cors_origins`
- Set `model_config = SettingsConfigDict(env_file=".env")`
- Create a `get_settings()` function decorated with `@lru_cache` that returns `Settings()`
- Create a module-level `settings = get_settings()` for easy imports

**Hint:** `cors_origins: list[str]` will automatically parse a comma-separated string from `.env`.

### 4b — `database.py`

- Create an async engine with `create_async_engine(settings.database_url, ...)`
  - `pool_pre_ping=True` — tests the connection before using it from the pool
  - `echo=settings.debug` — logs SQL in debug mode
- Create `AsyncSessionLocal` using `async_sessionmaker`
  - Set `expire_on_commit=False` — **important:** prevents "detached instance" errors in async
- Write a `get_db()` async generator function decorated with nothing (it's a plain `async def`)
  - `async with AsyncSessionLocal() as session:` → `yield session`
  - Commit on success, rollback on exception

### 4c — `security.py`

- Use `passlib.context.CryptContext(schemes=["bcrypt"])` for passwords
- Write `hash_password(plain: str) -> str`
- Write `verify_password(plain: str, hashed: str) -> bool`
- Write `create_access_token(user_id: int) -> str` — encodes `{"sub": str(user_id), "type": "access"}` with an expiry
- Write `create_refresh_token(user_id: int) -> str` — same but longer expiry, `"type": "refresh"`
- Write `decode_token(token: str) -> dict` — decodes with `jose.jwt.decode()`; let `JWTError` propagate

### 4d — `exceptions.py`

- Create a base `AppError(Exception)` with `status_code` and `detail` class attributes
- Subclass it for: `NotFoundError` (404), `ConflictError` (409), `ForbiddenError` (403), `UnauthorizedError` (401), `ValidationError` (422)
- Write a `register_exception_handlers(app: FastAPI)` function that registers an `@app.exception_handler(AppError)` returning a `JSONResponse`

### 4e — `pagination.py`

- Create a `PageParams` class (not a Pydantic model — a plain class with `__init__`)
  - Constructor takes `skip`, `limit`, `sort_by`, `sort_dir` with `Query(...)` defaults
  - FastAPI will automatically treat constructor parameters with `Query(...)` as query params when the class is used with `Depends()`
- Create a generic `Page(BaseModel, Generic[T])` with fields: `total`, `skip`, `limit`, `items: list[T]`

---

## Task 5 — Users Domain

**Goal:** The User ORM model and full CRUD for user profiles. Auth uses this domain, so build it first.

**Files to create:**

- `app/domains/__init__.py` (empty)
- `app/domains/users/__init__.py` (empty)
- `app/domains/users/models.py`
- `app/domains/users/schemas.py`
- `app/domains/users/repository.py`
- `app/domains/users/service.py`
- `app/domains/users/router.py`

### 5a — `models.py`

Implement the `User` ORM model inheriting from `Base` and `TimestampMixin`:

```
id, email, username, hashed_password, full_name, is_active, is_superuser
```

- `email` and `username` need `unique=True`
- `is_active` and `is_superuser` should have `default=True` / `default=False`

### 5b — `schemas.py`

Create these Pydantic schemas:

- `UserCreate` — `email`, `username`, `password`, `full_name` (for registration)
- `UserUpdate` — all fields optional (partial update)
- `UserResponse` — `id`, `email`, `username`, `full_name`, `is_active`, `created_at` — with `model_config = ConfigDict(from_attributes=True)` — **never include `hashed_password`**

### 5c — `repository.py`

Write async functions that take `(session: AsyncSession, ...)` and return ORM objects or `None`:

- `get_by_id(session, user_id)` → `User | None`
- `get_by_email(session, email)` → `User | None`
- `get_by_username(session, username)` → `User | None`
- `get_all(session, skip, limit)` → `list[User]`
- `create(session, **kwargs)` → `User`
- `update(session, user, data: dict)` → `User`
- `deactivate(session, user)` → sets `is_active = False`

**Hint:** Use `select(User).where(...)`, `await session.execute(stmt)`, then `.scalar_one_or_none()`.

### 5d — `service.py`

Business logic layer (validates, hashes passwords, raises domain errors):

- `create_user(session, data: UserCreate)` → check email/username not taken, hash password, call repository
- `get_user(session, user_id)` → call repository, raise `NotFoundError` if missing
- `update_user(session, user_id, data: UserUpdate, current_user)` → check permission (self or superuser)
- `deactivate_user(session, user_id, current_user)` → superuser only

### 5e — `router.py`

- `GET /` — list users (superuser only; use `Depends(get_current_user)` — implement `get_current_user` in Task 6, come back to wire permission check)
- `GET /{user_id}` — get user
- `PATCH /{user_id}` — update user
- `DELETE /{user_id}` — deactivate user

---

## Task 6 — Auth Domain

**Goal:** Registration, login (JWT), token refresh, and the `get_current_user` dependency that all protected routes use.

**Files to create:**

- `app/domains/auth/__init__.py` (empty)
- `app/domains/auth/schemas.py`
- `app/domains/auth/service.py`
- `app/domains/auth/router.py`

### 6a — `schemas.py`

- `TokenResponse` — `access_token: str`, `refresh_token: str`, `token_type: str = "bearer"`
- `RefreshRequest` — `refresh_token: str`

### 6b — `service.py`

- `authenticate_user(session, email, password)` → fetch user by email, verify password, return user or `None`
- `get_current_user(token, session)` → **this is a FastAPI dependency**
  - Depends on `OAuth2PasswordBearer(tokenUrl="/api/v1/auth/token")`
  - Decode the token, check `type == "access"`, load user from DB
  - Raise `UnauthorizedError` on any failure

### 6c — `router.py`

- `POST /register` → call `UserService.create_user`, return `UserResponse`
- `POST /token` → accept `OAuth2PasswordRequestForm` (FastAPI built-in), call `authenticate_user`, return `TokenResponse`
- `POST /refresh` → accept `RefreshRequest`, decode refresh token, issue new access token
- `GET /me` → `Depends(get_current_user)`, return current user

**Key:** The `POST /token` endpoint must accept form data, not JSON. Use `Annotated[OAuth2PasswordRequestForm, Depends()]` as the parameter type.

---

## Task 7 — Projects Domain

**Goal:** Project CRUD and project membership (with roles).

**Files to create:**

- `app/domains/projects/__init__.py` (empty)
- `app/domains/projects/models.py`
- `app/domains/projects/schemas.py`
- `app/domains/projects/repository.py`
- `app/domains/projects/service.py`
- `app/domains/projects/dependencies.py`
- `app/domains/projects/router.py`

### 7a — `models.py`

- `Project`: `id`, `name`, `key`, `description`, `owner_id` → FK to `User`, plus `TimestampMixin`
- `ProjectMember`: composite PK (`project_id`, `user_id`), `role` (string), `joined_at`
  - Add a `role` check constraint or use a Python enum mapped to string

### 7b — `schemas.py`

- `ProjectCreate` — `name`, `key`, `description`
- `ProjectUpdate` — all optional
- `ProjectResponse` — `id`, `name`, `key`, `description`, `owner_id`, `created_at`
- `MemberCreate` — `user_id: int`, `role: str`
- `MemberResponse` — `user_id`, `role`, `joined_at`, plus a nested `UserResponse`

### 7c — `dependencies.py`

These are FastAPI dependencies that check project membership before a route runs:

```python
async def require_project_member(
    project_id: int,
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_db),
) -> Project:
    # Load project, check user is a member, raise ForbiddenError if not
    ...

async def require_project_admin(project_id: int, ...) -> Project:
    # Same but role must be owner or admin
    ...
```

Routes use these as: `project: Project = Depends(require_project_member)`

### 7d — `router.py`

Wire up all project and member endpoints. Protected endpoints depend on `require_project_member` or `require_project_admin`.

**Note on auto-membership:** When a user creates a project (`POST /`), immediately insert a `ProjectMember` row with `role = "owner"` in the service layer.

---

## Task 8 — Issues Domain

**Goal:** The core domain. Issues live inside projects and support filtering, sorting, labels, and assignments.

**Files to create:**

- `app/domains/issues/__init__.py` (empty)
- `app/domains/issues/enums.py`
- `app/domains/issues/models.py`
- `app/domains/issues/schemas.py`
- `app/domains/issues/repository.py`
- `app/domains/issues/service.py`
- `app/domains/issues/router.py`

### 8a — `enums.py`

Use Python's `enum.StrEnum` (or `str, Enum`):

- `IssueStatus`: `open`, `in_progress`, `in_review`, `resolved`, `closed`
- `IssuePriority`: `low`, `medium`, `high`, `critical`
- `IssueType`: `bug`, `feature`, `task`, `improvement`

These will be stored as strings in the database and validated by Pydantic automatically when used in schemas.

### 8b — `models.py`

- `Issue`: all fields from the schema section; use the enums for status/priority/type columns
- `Label`: `id`, `name`, `color`, `project_id` FK
- `IssueLabel`: association table with composite PK — use `Table()` from SQLAlchemy (not a full ORM class)
  - Add a `secondary` relationship on `Issue` so you can do `issue.labels`

**Tip for `issue_number`:** Auto-increment a counter per project. The simplest approach: in the service, query `MAX(issue_number)` for the project and add 1. Wrap in a transaction to prevent races.

### 8c — `schemas.py`

- `IssueCreate` — `title`, `description`, `priority`, `issue_type`, `assignee_id`
- `IssueUpdate` — all optional
- `IssueResponse` — all fields + nested `assignee: UserResponse | None` + `labels: list[LabelResponse]`
- `LabelCreate` / `LabelUpdate` / `LabelResponse`
- `IssueListParams` — extends `PageParams` with: `status`, `priority`, `issue_type`, `assignee_id`, `search`

### 8d — `repository.py`

- `list_issues(session, project_id, params: IssueListParams)` — build a dynamic `select()` adding `.where()` clauses based on which params are set; apply `selectinload(Issue.labels)` and `selectinload(Issue.assignee)`; return `(items, total)`
- `get_issue(session, issue_id, project_id)` — with labels and assignee eagerly loaded
- `create_issue(session, data)`, `update_issue(session, issue, data)`, `delete_issue(session, issue)`
- Label attachment: `add_label(session, issue, label)` / `remove_label(session, issue, label)`

### 8e — `router.py`

All issue routes are nested under `/api/v1/projects/{project_id}/issues`. Use `require_project_member` from the projects domain for all of them.

---

## Task 9 — Comments Domain

**Goal:** Paginated comments on issues.

**Files to create:**

- `app/domains/comments/__init__.py` (empty)
- `app/domains/comments/models.py`
- `app/domains/comments/schemas.py`
- `app/domains/comments/repository.py`
- `app/domains/comments/service.py`
- `app/domains/comments/router.py`

This is the smallest domain. Follow the same pattern as users:

- `Comment` model: `id`, `content`, `issue_id`, `author_id`, timestamps
- `CommentCreate` (`content`), `CommentUpdate` (`content` optional), `CommentResponse` (with nested `author: UserResponse`)
- Permission on edit/delete: `author_id == current_user.id` OR `current_user.is_superuser`

---

## Task 10 — `main.py`

**Goal:** Wire everything together into one FastAPI application.

**File to create:** `app/main.py`

What to implement:

1. `@asynccontextmanager async def lifespan(app)` — startup/shutdown
2. `app = FastAPI(title=..., lifespan=lifespan)`
3. `app.add_middleware(CORSMiddleware, ...)` using `settings.cors_origins`
4. `register_exception_handlers(app)` from `core/exceptions.py`
5. `app.include_router(...)` for every domain router with the correct prefix and tags
6. `@app.get("/health")` returning `{"status": "ok"}`

**Router registration example:**

```python
from app.domains.auth.router import router as auth_router
from app.domains.users.router import router as users_router

app.include_router(auth_router,    prefix="/api/v1/auth",     tags=["Auth"])
app.include_router(users_router,   prefix="/api/v1/users",    tags=["Users"])
# etc.
```

---

## Task 11 — Alembic Migrations

**Goal:** Generate and apply the initial database schema from your ORM models.

- [ ] Initialize Alembic with the async template
  ```bash
  alembic init -t async alembic
  ```
- [ ] Edit `alembic/env.py`:
  - Import `settings` from `app.core.config` and set `config.set_main_option("sqlalchemy.url", settings.database_url)`
  - Import `Base` from `app.shared.base_model`
  - Import all ORM models so Alembic can see the tables:
    ```python
    import app.domains.users.models      # noqa
    import app.domains.projects.models   # noqa
    import app.domains.issues.models     # noqa
    import app.domains.comments.models   # noqa
    ```
  - Set `target_metadata = Base.metadata`
- [ ] Edit `alembic.ini` — set `sqlalchemy.url` to a placeholder (you'll override it in `env.py`)
- [ ] Generate the first migration
  ```bash
  alembic revision --autogenerate -m "initial schema"
  ```
- [ ] Review the generated file in `alembic/versions/` — check that all your tables appear
- [ ] Apply the migration
  ```bash
  alembic upgrade head
  ```

**When done:** Connect to SQL Server and verify all tables exist.

---

## Task 12 — Manual Testing via Swagger

**Goal:** Walk through the full user journey in your browser to confirm everything works end-to-end.

- [ ] Start the API: `uvicorn app.main:app --reload`
- [ ] Open `http://localhost:8000/docs`
- [ ] Walk through this sequence:
  1. `POST /api/v1/auth/register` — create a user
  2. `POST /api/v1/auth/token` — log in, copy the `access_token`
  3. Click "Authorize" in Swagger, paste the token
  4. `POST /api/v1/projects` — create a project
  5. `POST /api/v1/projects/{id}/labels` — create a label
  6. `POST /api/v1/projects/{id}/issues` — create an issue
  7. `POST /api/v1/projects/{id}/issues/{id}/labels/{label_id}` — attach label
  8. `GET /api/v1/projects/{id}/issues?status=open` — list with filter
  9. `POST /api/v1/issues/{id}/comments` — add a comment
  10. `POST /api/v1/auth/refresh` — test token refresh

---

## Bonus Tasks (after the core is working)

- [ ] **Input validation**: Add more Pydantic `Field(...)` constraints (e.g., `color` must match `^#[0-9A-Fa-f]{6}$`)
- [ ] **Unit tests**: Set up `pytest` + `pytest-asyncio` + `httpx` and write tests for the service layer using an in-memory SQLite database (or a test SQL Server DB)
- [ ] **Rate limiting**: Add `slowapi` middleware to rate-limit the auth endpoints
- [ ] **Structured logging**: Use Python's `logging` module with JSON output, add a middleware that logs every request with its duration and status code
- [ ] **Background tasks**: Use FastAPI's `BackgroundTasks` to send a (fake/logged) email notification when an issue is assigned
