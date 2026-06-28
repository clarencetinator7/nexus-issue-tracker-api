from pydantic import BaseModel

from app.domains.users.schemas import UserResponse


class ProjectResponse(BaseModel):
    id: int
    name: str
    key: str
    description: str | None = None
    owner: UserResponse


class ProjectCreate(BaseModel):
    name: str
    key: str
    description: str | None = None


class ProjectUpdate(BaseModel):
    name: str | None = None
    key: str | None = None
    description: str | None = None
