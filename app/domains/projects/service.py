from sqlalchemy.ext.asyncio import AsyncSession
from app.core.exceptions import ConflictError
from app.domains.projects import repository
from app.domains.projects.schemas import (
    LabelCreate,
    LabelUpdate,
    ProjectCreate,
    ProjectMemberAdd,
    ProjectUpdate,
)
from app.domains.users.models import User


async def get_user_projects(session: AsyncSession, user: User):
    return await repository.get_all_user_projects(session, user.id)


async def get_user_project_by_id(session: AsyncSession, project_id: int):
    return await repository.get_project_by_id(session, project_id)


async def create_project(session: AsyncSession, new_project: ProjectCreate, user: User):
    project = await repository.create_project(
        session,
        name=new_project.name,
        key=new_project.key,
        description=new_project.description,
        owner_id=user.id,
    )
    await repository.add_member(
        session, project_id=project.id, user_id=user.id, role="owner"
    )

    return project


async def add_member(
    session: AsyncSession, project_id: int, new_member: ProjectMemberAdd
):
    # Check if the user is already a member of the project
    existing_member = await repository.get_project_membership_by_user_id(
        session, project_id, new_member.user_id
    )

    if existing_member:
        raise ConflictError("User is already a member of the project.")

    return await repository.add_member(
        session, project_id=project_id, user_id=new_member.user_id, role=new_member.role
    )


async def update_project(
    session: AsyncSession, project_id: int, new_project: ProjectUpdate
):
    return await repository.update_project(
        session, project_id, **new_project.model_dump(exclude_unset=True)
    )


async def delete_project(session: AsyncSession, project_id: int):
    return await repository.delete_project(session, project_id)


async def get_all_project_members(session: AsyncSession, project_id: int):
    return await repository.get_all_project_members(session, project_id)


async def get_project_labels(session: AsyncSession, project_id: int):
    return await repository.get_project_labels(session, project_id)


async def create_project_label(
    session: AsyncSession, project_id: int, data: LabelCreate
):
    return await repository.create_project_label(
        session,
        project_id,
        name=data.name,
        color=data.color,
    )


async def update_project_label(
    session: AsyncSession, project_id: int, label_id: int, data: LabelUpdate
):
    return await repository.update_project_label(
        session, project_id, label_id, **data.model_dump(exclude_unset=True)
    )


async def delete_project_label(session: AsyncSession, project_id: int, label_id: int):
    return await repository.delete_project_label(session, project_id, label_id)
