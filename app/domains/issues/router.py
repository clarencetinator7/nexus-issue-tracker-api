from fastapi import APIRouter
from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.domains.auth.service import get_current_user
from app.domains.issues.schemas import (
    CreateIssueRequest,
    IssueResponse,
    UpdateIssueRequest,
)
from app.domains.projects.dependencies import require_project_member
from app.domains.issues import service
from app.domains.users.models import User

router = APIRouter()


@router.post(
    "/", response_model=IssueResponse, dependencies=[Depends(require_project_member)]
)
async def create_issue(
    project_id: int,
    data: CreateIssueRequest,
    session: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return await service.create_issue(session, current_user, project_id, data)


@router.get(
    "/",
    response_model=list[IssueResponse],
    dependencies=[Depends(require_project_member)],
)
async def list_issues(
    project_id: int,
    session: AsyncSession = Depends(get_db),
):
    return await service.get_all_issues(session, project_id)


@router.get(
    "/{issue_id}",
    response_model=IssueResponse,
    dependencies=[Depends(require_project_member)],
)
async def get_issue(
    issue_id: int,
    session: AsyncSession = Depends(get_db),
):
    return await service.get_issue_by_id(session, issue_id)


# Update issue by id
@router.patch(
    "/{issue_id}",
    response_model=IssueResponse,
    dependencies=[Depends(require_project_member)],
)
async def update_issue(
    data: UpdateIssueRequest,
    issue_id: int,
    session: AsyncSession = Depends(get_db),
):
    return await service.update_issue(session, issue_id, data)


@router.delete("/{issue_id}", dependencies=[Depends(require_project_member)])
async def delete_issue(
    issue_id: int,
    session: AsyncSession = Depends(get_db),
):
    return await service.delete_issue(session, issue_id)


@router.post(
    "/{issue_id}/labels/{label_id}", dependencies=[Depends(require_project_member)]
)
async def add_label_to_issue(
    project_id: int,
    issue_id: int,
    label_id: int,
    session: AsyncSession = Depends(get_db),
):
    return await service.add_label_to_issue(session, project_id, issue_id, label_id)


@router.delete(
    "/{issue_id}/labels/{label_id}", dependencies=[Depends(require_project_member)]
)
async def delete_label_from_issue(
    project_id: int,
    issue_id: int,
    label_id: int,
    session: AsyncSession = Depends(get_db),
):
    return await service.remove_label_from_issue(
        session, project_id, issue_id, label_id
    )
