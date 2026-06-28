from fastapi import Depends

from app.core.exceptions import ForbiddenError
from app.domains.auth.service import get_current_user
from app.domains.users.models import User


async def require_superuser(user: User = Depends(get_current_user)) -> User:
    if not user.is_superuser:
        raise ForbiddenError()
    return user
