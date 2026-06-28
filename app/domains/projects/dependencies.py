from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncSession
from app.core.database import get_db
from app.domains.auth.service import get_current_user
from app.domains.users.models import User
from app.core.exceptions import ForbiddenError
from app.domains.projects.repository import get_project_members

async def require_project_member(
  project_id: int,
  session: AsyncSession = Depends(get_db),
  current_user: User = Depends(get_current_user)
):
  # Check if the current user is a member of the project with the given project_id
  project_members = await get_project_members(session, project_id)
  if not any(member.user_id == current_user.id for member in project_members):
    raise ForbiddenError("User is not a member of the project")
  return
