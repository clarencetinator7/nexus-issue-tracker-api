from datetime import datetime

from pydantic import BaseModel, ConfigDict

from app.domains.issues.enums import IssuePriority, IssueStatus, IssueType
from app.domains.projects.schemas import LabelResponse
from app.domains.users.schemas import UserResponse, UserSummary


class IssueResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    issue_number: int
    title: str
    description: str | None = None
    status: IssueStatus
    priority: IssuePriority
    issue_type: IssueType

    assignee: UserSummary | None = None
    reporter: UserSummary
    labels: list[LabelResponse]
    comments: list[dict] = []  # TODO: Update this when comment schema is implemented

    resolved_at: datetime | None = None
    updated_at: datetime
    created_at: datetime


class CreateIssueRequest(BaseModel):
    title: str
    description: str | None = None
    status: IssueStatus | None = IssueStatus.OPEN
    priority: IssuePriority | None = IssuePriority.MEDIUM
    issue_type: IssueType | None = IssueType.TASK
    assignee_id: int | None = None


class UpdateIssueRequest(BaseModel):
    title: str | None = None
    description: str | None = None
    status: IssueStatus | None = None
    priority: IssuePriority | None = None
    issue_type: IssueType | None = None
    assignee_id: int | None = None
