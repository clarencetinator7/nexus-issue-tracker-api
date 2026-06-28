from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from app.domains.projects.models import Project, ProjectMember


async def create_project(session: AsyncSession, **kwargs) -> Project:
    project = Project(**kwargs)
    session.add(project)
    await session.flush()
    return project


async def add_member(session: AsyncSession, **kwargs) -> ProjectMember:
    member = ProjectMember(**kwargs)
    session.add(member)
    await session.flush()
    return member


async def get_project_members(
    session: AsyncSession, project_id: int
) -> list[ProjectMember]:
    result = await session.execute(
        select(ProjectMember).where(ProjectMember.project_id == project_id)
    )
    return list(result.scalars().all())


async def get_all_user_projects(session: AsyncSession, user_id: int) -> list[Project]:
    result = await session.execute(
        select(Project).join(ProjectMember).where(ProjectMember.user_id == user_id)
    )
    return list(result.scalars().all())


async def get_project_by_id(session: AsyncSession, project_id: int) -> Project | None:
    result = await session.execute(select(Project).where(Project.id == project_id))
    return result.scalars().first()
