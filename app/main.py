from fastapi import FastAPI

from app.core.exceptions import register_exception_handlers
from app.domains.auth.router import router as auth_router
from app.domains.users.router import router as users_router
from app.domains.projects.router import router as projects_router
from app.domains.issues.router import router as issues_router

# Import all models so SQLAlchemy can resolve cross-domain relationships at startup
import app.domains.issues.models  # noqa: F401
import app.domains.comments.models  # noqa: F401

app = FastAPI(title="Issue Tracker API", version="0.1.0")

register_exception_handlers(app)

app.include_router(auth_router, prefix="/api/v1/auth", tags=["Auth"])
app.include_router(users_router, prefix="/api/v1/users", tags=["Users"])
app.include_router(projects_router, prefix="/api/v1/projects", tags=["Projects"])
app.include_router(
    issues_router, prefix="/api/v1/projects/{project_id}/issues", tags=["Issues"]
)


@app.get("/health")
async def health():
    return {"status": "ok"}
