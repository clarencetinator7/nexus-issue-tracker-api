from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from app.core.database import get_db
from app.domains.auth.service import get_current_user
from app.domains.projects.dependencies import (
    require_project_admin,
    require_project_member,
    require_project_owner,
)
from app.domains.projects.schemas import (
    LabelCreate,
    LabelResponse,
    LabelUpdate,
    ProjectCreate,
    ProjectMemberAdd,
    ProjectMembersResponse,
    ProjectResponse,
    ProjectUpdate,
)
from app.domains.users.models import User
from app.domains.projects import service

router = APIRouter()


@router.get("/", response_model=list[ProjectResponse])
async def get_user_projects(
    session: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return await service.get_user_projects(session, current_user)


@router.post("/", response_model=ProjectResponse)
async def create_project(
    data: ProjectCreate,
    session: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return await service.create_project(session, data, current_user)


@router.get(
    "/{project_id}",
    response_model=ProjectResponse,
    dependencies=[Depends(require_project_member)],
)
async def get_user_project_by_id(
    project_id: int,
    session: AsyncSession = Depends(get_db),
):
    return await service.get_user_project_by_id(session, project_id)


@router.patch(
    "/{project_id}",
    response_model=ProjectResponse,
    dependencies=[Depends(require_project_admin)],
)
async def update_project(
    project_id: int,
    data: ProjectUpdate,
    session: AsyncSession = Depends(get_db),
):
    return await service.update_project(session, project_id, data)


@router.delete(
    "/{project_id}",
    status_code=204,
    dependencies=[Depends(require_project_owner)],
)
async def delete_project(
    project_id: int,
    session: AsyncSession = Depends(get_db),
):
    return await service.delete_project(session, project_id)


@router.get(
    "/{project_id}/members",
    response_model=list[ProjectMembersResponse],
    dependencies=[Depends(require_project_member)],
)
async def get_project_members(
    project_id: int,
    session: AsyncSession = Depends(get_db),
):
    return await service.get_all_project_members(session, project_id)


@router.post(
    "/{project_id}/members",
    response_model=ProjectMembersResponse,
    dependencies=[Depends(require_project_admin)],
)
async def add_project_member(
    project_id: int,
    data: ProjectMemberAdd,
    session: AsyncSession = Depends(get_db),
):
    return await service.add_member(session, project_id, data)


@router.get(
    "/{project_id}/labels",
    response_model=list[LabelResponse],
    dependencies=[Depends(require_project_member)],
)
async def get_project_labels(
    project_id: int,
    session: AsyncSession = Depends(get_db),
):
    return await service.get_project_labels(session, project_id)


@router.post(
    "/{project_id}/labels",
    response_model=LabelResponse,
    dependencies=[Depends(require_project_admin)],
)
async def create_project_label(
    project_id: int,
    data: LabelCreate,
    session: AsyncSession = Depends(get_db),
):
    return await service.create_project_label(session, project_id, data)


@router.patch(
    "/{project_id}/labels/{label_id}",
    response_model=LabelResponse,
    dependencies=[Depends(require_project_admin)],
)
async def update_project_label(
    project_id: int,
    label_id: int,
    data: LabelUpdate,
    session: AsyncSession = Depends(get_db),
):
    return await service.update_project_label(session, project_id, label_id, data)


@router.delete(
    "/{project_id}/labels/{label_id}",
    status_code=204,
    dependencies=[Depends(require_project_admin)],
)
async def delete_project_label(
    project_id: int,
    label_id: int,
    session: AsyncSession = Depends(get_db),
):
    return await service.delete_project_label(session, project_id, label_id)
