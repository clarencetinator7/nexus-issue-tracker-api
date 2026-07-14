from datetime import UTC, datetime
from sqlalchemy.ext.asyncio import AsyncSession
from app.core.exceptions import ConflictError, NotFoundError, ValidationError
from app.domains.issues.enums import IssueStatus
from app.domains.issues.models import Issue
from app.domains.issues.schemas import CreateIssueRequest, UpdateIssueRequest
from app.domains.users.models import User
from app.domains.issues import repository
from app.domains.projects.repository import get_project_membership_by_user_id


async def create_issue(
    session: AsyncSession, user: User, project_id: int, data: CreateIssueRequest
) -> Issue:

    # Check if assignee_id is provided and if the user is a member of the project
    if data.assignee_id:
        existing_member = await get_project_membership_by_user_id(
            session, project_id, data.assignee_id
        )

        if not existing_member:
            raise ValidationError("Assignee must be a member of the project.")

    issue_count = await repository.count_project_issues(session, project_id)

    issue = await repository.create_issue(
        session,
        project_id=project_id,
        reporter_id=user.id,
        issue_number=issue_count + 1,
        **data.model_dump(),
    )

    return issue


async def get_all_issues(session: AsyncSession, project_id: int) -> list[Issue]:
    return await repository.get_all_issues(session, project_id)


async def get_issue_by_id(session: AsyncSession, issue_id: int) -> Issue:
    issue = await repository.get_issue_by_id(session, issue_id)
    if not issue:
        raise NotFoundError("Issue not found.")

    return issue


async def update_issue(
    session: AsyncSession, issue_id: int, data: UpdateIssueRequest
) -> Issue | None:
    issue = await get_issue_by_id(session, issue_id)

    changes = data.model_dump(exclude_unset=True)

    if "status" in changes:
        if changes["status"] == IssueStatus.RESOLVED:
            changes["resolved_at"] = datetime.now(UTC)
        elif issue.status == IssueStatus.RESOLVED:
            changes["resolved_at"] = None

    if "assignee_id" in changes:
        await _validate_project_membership(
            session, issue.project_id, changes["assignee_id"]
        )

    if "reporter_id" in changes:
        await _validate_project_membership(
            session, issue.project_id, changes["reporter_id"]
        )

    return await repository.update_issue(session, issue_id, **changes)


async def delete_issue(session: AsyncSession, issue_id: int) -> None:
    await repository.delete_issue(session, issue_id)


async def add_label_to_issue(
    session: AsyncSession, project_id: int, issue_id: int, label_id: int
) -> Issue:
    issue = await get_issue_by_id(session, issue_id)

    label = await repository.get_label_by_id(session, label_id)
    if not label:
        raise NotFoundError("Label not found.")
    if label.project_id != project_id:
        raise ValidationError("Label does not belong to this project.")
    if label in issue.labels:
        raise ConflictError("Label is already attached to this issue.")

    return await repository.add_label_to_issue(session, issue, label)


async def remove_label_from_issue(
    session: AsyncSession, project_id: int, issue_id: int, label_id: int
) -> Issue:
    issue = await get_issue_by_id(session, issue_id)

    label = await repository.get_label_by_id(session, label_id)
    if not label:
        raise NotFoundError("Label not found.")
    if label.project_id != project_id:
        raise ValidationError("Label does not belong to this project.")
    if label not in issue.labels:
        raise ConflictError("Label is not attached to this issue.")

    return await repository.remove_label_from_issue(session, issue, label)


async def _validate_project_membership(
    session: AsyncSession, project_id: int, user_id: int
):
    membership = await get_project_membership_by_user_id(session, project_id, user_id)
    if not membership:
        raise ValidationError("User must be a member of the project.")
