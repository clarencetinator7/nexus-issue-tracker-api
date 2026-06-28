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

async def get_project_members(session: AsyncSession, project_id: int) -> list[ProjectMember]:
    result = await session.execute(
        select(ProjectMember).where(ProjectMember.project_id == project_id)
    )
    return list(result.scalars().all())


