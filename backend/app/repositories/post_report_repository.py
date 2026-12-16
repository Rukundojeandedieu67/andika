"""Post report persistence."""

from __future__ import annotations

import uuid
from datetime import datetime

from sqlalchemy import ColumnElement, func, select
from sqlalchemy.orm import Session, joinedload

from app.models.comment_report import ReportStatus
from app.models.post_report import PostReport


class PostReportRepository:
    """Read and write reports filed against posts."""

    def __init__(self, session: Session) -> None:
        self.session = session

    def add(self, report: PostReport) -> PostReport:
        self.session.add(report)
        self.session.flush()
        return report

    def get(self, report_id: uuid.UUID) -> PostReport | None:
        return self.session.scalar(
            select(PostReport)
            .options(
                joinedload(PostReport.reporter),
                joinedload(PostReport.post),
            )
            .where(PostReport.id == report_id)
        )

    def find_existing(
        self, post_id: uuid.UUID, reporter_id: uuid.UUID
    ) -> PostReport | None:
        return self.session.scalar(
            select(PostReport).where(
                PostReport.post_id == post_id,
                PostReport.reporter_id == reporter_id,
            )
        )

    def page(
        self,
        *,
        page: int,
        page_size: int,
        status: ReportStatus | None,
        post_id: uuid.UUID | None,
        created_from: datetime | None,
        created_to: datetime | None,
    ) -> tuple[list[PostReport], int]:
        clauses: list[ColumnElement[bool]] = []
        if status is not None:
            clauses.append(PostReport.status == status)
        if post_id is not None:
            clauses.append(PostReport.post_id == post_id)
        if created_from is not None:
            clauses.append(PostReport.created_at >= created_from)
        if created_to is not None:
            clauses.append(PostReport.created_at <= created_to)
        total = self.session.scalar(select(func.count(PostReport.id)).where(*clauses))
        rows = self.session.scalars(
            select(PostReport)
            .options(
                joinedload(PostReport.reporter),
                joinedload(PostReport.post),
            )
            .where(*clauses)
            .order_by(PostReport.created_at.desc(), PostReport.id.desc())
            .offset((page - 1) * page_size)
            .limit(page_size)
        ).unique().all()
        return list(rows), int(total or 0)
