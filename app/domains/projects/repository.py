from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from sqlalchemy.orm import selectinload
from app.domains.issues.models import Label
from app.domains.projects.models import Project, ProjectMember


async def get_all_user_projects(session: AsyncSession, user_id: int) -> list[Project]:
    result = await session.execute(
        select(Project).join(ProjectMember).where(ProjectMember.user_id == user_id)
    )
    return list(result.scalars().all())


async def get_project_by_id(session: AsyncSession, project_id: int) -> Project | None:
    result = await session.execute(select(Project).where(Project.id == project_id))
    return result.scalars().first()


async def create_project(session: AsyncSession, **kwargs) -> Project:
    project = Project(**kwargs)
    session.add(project)
    await session.flush()
    return project


async def update_project(
    session: AsyncSession, project_id: int, **kwargs
) -> Project | None:
    result = await session.execute(select(Project).where(Project.id == project_id))
    project = result.scalars().first()
    if not project:
        return None

    for key, value in kwargs.items():
        setattr(project, key, value)

    await session.flush()
    return project


async def delete_project(session: AsyncSession, project_id: int) -> bool:
    result = await session.execute(select(Project).where(Project.id == project_id))
    project = result.scalars().first()
    if not project:
        return False

    await session.delete(project)
    await session.flush()
    return True


async def add_member(session: AsyncSession, **kwargs) -> ProjectMember:
    member = ProjectMember(**kwargs)
    session.add(member)
    await session.flush()
    await session.refresh(member, ["user"])
    return member


async def get_project_membership_by_user_id(
    session: AsyncSession, project_id: int, user_id: int
) -> ProjectMember | None:
    result = await session.execute(
        select(ProjectMember)
        .where(ProjectMember.project_id == project_id, ProjectMember.user_id == user_id)
        .options(selectinload(ProjectMember.user))
    )
    return result.scalar_one_or_none()


async def get_all_project_members(
    session: AsyncSession, project_id: int
) -> list[ProjectMember]:
    result = await session.execute(
        select(ProjectMember)
        .where(ProjectMember.project_id == project_id)
        .options(selectinload(ProjectMember.user))
    )
    return list(result.scalars().all())


# ----- LABELS -----


async def get_project_labels(session: AsyncSession, project_id: int) -> list[Label]:
    result = await session.execute(select(Label).where(Label.project_id == project_id))
    return list(result.scalars().all())


async def create_project_label(
    session: AsyncSession, project_id: int, **kwargs
) -> Label:
    label = Label(project_id=project_id, **kwargs)
    session.add(label)
    await session.flush()
    await session.refresh(label)
    return label


async def update_project_label(
    session: AsyncSession, project_id: int, label_id: int, **kwargs
) -> Label | None:
    result = await session.execute(
        select(Label).where(Label.project_id == project_id, Label.id == label_id)
    )
    label = result.scalars().first()

    if not label:
        return None

    for key, value in kwargs.items():
        setattr(label, key, value)

    await session.flush()
    await session.refresh(label)
    return label


async def delete_project_label(
    session: AsyncSession, project_id: int, label_id: int
) -> bool:
    result = await session.execute(
        select(Label).where(Label.project_id == project_id, Label.id == label_id)
    )
    label = result.scalars().first()

    if not label:
        return False

    await session.delete(label)
    await session.flush()
    return True
