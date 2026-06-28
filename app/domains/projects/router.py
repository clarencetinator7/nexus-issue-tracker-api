from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from app.core.database import get_db
from app.domains.auth.service import get_current_user
from app.domains.projects.dependencies import require_project_member
from app.domains.projects.schemas import ProjectCreate, ProjectResponse
from app.domains.users.models import User
from app.domains.projects import service

router = APIRouter()


@router.get("/", response_model=list[ProjectResponse])
async def get_user_projects(
    session: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return await service.get_user_projects(session, current_user)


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


@router.post("/", response_model=ProjectResponse)
async def create_project(
    data: ProjectCreate,
    session: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return await service.create_project(session, data, current_user)
