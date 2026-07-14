from sqlalchemy import func, select
from sqlalchemy.orm import selectinload
from sqlalchemy.ext.asyncio import AsyncSession
from app.domains.issues.models import Issue, Label


async def count_project_issues(session: AsyncSession, project_id: int) -> int:
    result = await session.execute(
        select(func.count()).select_from(Issue).where(Issue.project_id == project_id)
    )
    return result.scalar_one()


async def create_issue(session: AsyncSession, project_id: int, **kwargs) -> Issue:
    issue = Issue(project_id=project_id, **kwargs)
    session.add(issue)
    await session.flush()
    await session.refresh(
        issue, ["project", "assignee", "reporter", "labels", "comments"]
    )
    return issue


async def get_all_issues(session: AsyncSession, project_id: int) -> list[Issue]:
    result = await session.execute(
        select(Issue)
        .where(Issue.project_id == project_id)
        .options(
            selectinload(Issue.assignee),
            selectinload(Issue.reporter),
            selectinload(Issue.labels),
            selectinload(Issue.comments),
        )
    )
    return list(result.scalars().all())


async def get_issue_by_id(session: AsyncSession, issue_id: int) -> Issue | None:
    result = await session.execute(
        select(Issue)
        .where(Issue.id == issue_id)
        .options(
            selectinload(Issue.assignee),
            selectinload(Issue.reporter),
            selectinload(Issue.labels),
            selectinload(Issue.comments),
        )
    )
    return result.scalar_one_or_none()


async def update_issue(session: AsyncSession, issue_id: int, **kwargs) -> Issue | None:
    result = await session.execute(select(Issue).where(Issue.id == issue_id))
    issue = result.scalars().first()

    if not issue:
        return None

    for key, value in kwargs.items():
        setattr(issue, key, value)

    await session.flush()
    await session.refresh(
        issue, ["project", "assignee", "reporter", "labels", "comments"]
    )
    return issue


async def delete_issue(session: AsyncSession, issue_id: int) -> bool:
    result = await session.execute(select(Issue).where(Issue.id == issue_id))
    issue = result.scalars().first()

    if not issue:
        return False

    await session.delete(issue)
    await session.flush()
    return True


async def get_label_by_id(session: AsyncSession, label_id: int) -> Label | None:
    result = await session.execute(select(Label).where(Label.id == label_id))
    return result.scalar_one_or_none()


async def add_label_to_issue(
    session: AsyncSession, issue: Issue, label: Label
) -> Issue:
    issue.labels.append(label)
    await session.flush()
    return issue


async def remove_label_from_issue(
    session: AsyncSession, issue: Issue, label: Label
) -> Issue:
    issue.labels.remove(label)
    await session.flush()
    return issue
