from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncSession
from app.core.database import get_db
from app.domains.auth.service import get_current_user
from app.domains.users.models import User
from app.core.exceptions import ForbiddenError, NotFoundError
from app.domains.projects.repository import get_project_membership_by_user_id


async def require_project_member(
    project_id: int,
    session: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    # Check if the current user is a member of the project with the given project_id
    project_member = await get_project_membership_by_user_id(
        session, project_id, current_user.id
    )
    if not project_member:
        raise NotFoundError("Project not found.")
    return


async def require_project_admin(
    project_id: int,
    session: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    project_member = await get_project_membership_by_user_id(
        session, project_id, current_user.id
    )

    if not project_member:
        raise NotFoundError("Project not found.")

    if project_member.role not in ["admin", "owner"]:
        raise ForbiddenError("User is not an admin of the project")

    return


async def require_project_owner(
    project_id: int,
    session: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    project_member = await get_project_membership_by_user_id(
        session, project_id, current_user.id
    )

    if not project_member:
        raise NotFoundError("Project not found.")

    if project_member.role not in ["admin"]:
        raise ForbiddenError("User is not an admin of the project")

    return
