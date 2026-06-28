from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from app.core.database import get_db
from app.domains.auth.service import get_current_user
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


@router.post("/", response_model=ProjectResponse)
async def create_project(
    data: ProjectCreate,
    session: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return await service.create_project(session, data, current_user)
