from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import ConflictError, ForbiddenError, NotFoundError
from app.core.security import hash_password
from app.domains.users import repository
from app.domains.users.models import User
from app.domains.users.schemas import UserCreate, UserUpdate


async def create_user(session: AsyncSession, data: UserCreate) -> User:
    if await repository.get_by_email(session, data.email):
        raise ConflictError("Email is already registered.")
    if await repository.get_by_username(session, data.username):
        raise ConflictError("Username is already taken.")

    return await repository.create_user(
        session,
        email=data.email,
        username=data.username,
        hashed_password=hash_password(data.password),
        full_name=data.full_name,
    )


async def get_user(session: AsyncSession, user_id: int) -> User:
    user = await repository.get_by_id(session, user_id)
    if not user:
        raise NotFoundError("User not found.")
    return user


async def get_all_users(session: AsyncSession, skip: int, limit: int) -> list[User]:
    return await repository.get_all(session, skip=skip, limit=limit)


async def update_user(session: AsyncSession, user_id: int, data: UserUpdate, current_user: User) -> User:
    if current_user.id != user_id and not current_user.is_superuser:
        raise ForbiddenError()

    user = await get_user(session, user_id)
    changes = data.model_dump(exclude_unset=True)

    if "password" in changes:
        changes["hashed_password"] = hash_password(changes.pop("password"))

    return await repository.update(session, user, changes)


async def deactivate_user(session: AsyncSession, user_id: int) -> User:
    user = await get_user(session, user_id)
    return await repository.deactivate(session, user)