from datetime import datetime

from pydantic import BaseModel, ConfigDict

from app.domains.users.schemas import UserResponse


class ProjectResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    key: str
    description: str | None = None
    created_at: datetime
    updated_at: datetime


class ProjectMembersResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    project_id: int
    user: UserResponse
    role: str
    joined_at: datetime


class ProjectCreate(BaseModel):
    name: str
    key: str
    description: str | None = None


class ProjectUpdate(BaseModel):
    name: str | None = None
    key: str | None = None
    description: str | None = None


class ProjectMemberAdd(BaseModel):
    user_id: int
    role: str


class LabelResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    color: str


class LabelCreate(BaseModel):
    name: str
    color: str


class LabelUpdate(BaseModel):
    name: str | None = None
    color: str | None = None
