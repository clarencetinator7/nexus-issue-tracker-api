from __future__ import annotations

from datetime import datetime
from typing import TYPE_CHECKING, Optional

from sqlalchemy import Column, DateTime, ForeignKey, Integer, String, Table, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.domains.issues.enums import IssuePriority, IssueStatus, IssueType
from app.shared.base_model import Base, TimestampMixin

if TYPE_CHECKING:
    from app.domains.projects.models import Project
    from app.domains.users.models import User
    from app.domains.comments.models import Comment

# Association table — no ORM class needed, just a plain Table
issue_label_table = Table(
    "issue_labels",
    Base.metadata,
    Column("issue_id", Integer, ForeignKey("issues.id"), primary_key=True),
    Column("label_id", Integer, ForeignKey("labels.id"), primary_key=True),
)


class Label(Base):
    __tablename__ = "labels"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(100), nullable=False)
    color: Mapped[str] = mapped_column(String(7), nullable=False, default="#6B7280")
    project_id: Mapped[int] = mapped_column(ForeignKey("projects.id"), nullable=False)

    issues: Mapped[list["Issue"]] = relationship(
        "Issue", secondary=issue_label_table, back_populates="labels"
    )


class Issue(Base, TimestampMixin):
    __tablename__ = "issues"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    issue_number: Mapped[int] = mapped_column(Integer, nullable=False)
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    status: Mapped[str] = mapped_column(
        String(20), nullable=False, default=IssueStatus.OPEN
    )
    priority: Mapped[str] = mapped_column(
        String(20), nullable=False, default=IssuePriority.MEDIUM
    )
    issue_type: Mapped[str] = mapped_column(
        String(20), nullable=False, default=IssueType.TASK
    )
    project_id: Mapped[int] = mapped_column(ForeignKey("projects.id"), nullable=False)
    reporter_id: Mapped[int] = mapped_column(ForeignKey("users.id"), nullable=False)
    assignee_id: Mapped[Optional[int]] = mapped_column(
        ForeignKey("users.id"), nullable=True
    )
    resolved_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True), nullable=True
    )

    project: Mapped["Project"] = relationship("Project")
    reporter: Mapped["User"] = relationship("User", foreign_keys=[reporter_id])
    assignee: Mapped[Optional["User"]] = relationship("User", foreign_keys=[assignee_id])
    labels: Mapped[list["Label"]] = relationship(
        "Label", secondary=issue_label_table, back_populates="issues"
    )
    comments: Mapped[list["Comment"]] = relationship(
        "Comment", back_populates="issue", cascade="all, delete-orphan"
    )
