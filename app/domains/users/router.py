from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.pagination import PageParams
from app.domains.auth.service import get_current_user
from app.domains.users import service
from app.domains.users.dependencies import require_superuser
from app.domains.users.models import User
from app.domains.users.schemas import UserResponse, UserUpdate

router = APIRouter()


@router.get("/", response_model=list[UserResponse], dependencies=[Depends(require_superuser)])
async def list_users(
    params: PageParams = Depends(),
    session: AsyncSession = Depends(get_db),
):
    return await service.get_all_users(session, skip=params.skip, limit=params.limit)


@router.get("/{user_id}", response_model=UserResponse, dependencies=[Depends(get_current_user)])
async def get_user(
    user_id: int,
    session: AsyncSession = Depends(get_db),
):
    return await service.get_user(session, user_id)


@router.patch("/{user_id}", response_model=UserResponse)
async def update_user(
    user_id: int,
    data: UserUpdate,
    session: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return await service.update_user(session, user_id, data, current_user)


@router.delete("/{user_id}", response_model=UserResponse, dependencies=[Depends(require_superuser)])
async def deactivate_user(
    user_id: int,
    session: AsyncSession = Depends(get_db),
):
    return await service.deactivate_user(session, user_id)
