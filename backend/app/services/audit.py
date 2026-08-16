"""
Audit log service — records admin actions for compliance.
All admin mutations should call log_action().
"""

from __future__ import annotations

import json
import uuid
from typing import Any

from sqlalchemy.orm import Session

from app.core.logging import get_logger
from app.models.auth import Profile
from app.models.cms import AuditLog

logger = get_logger(__name__)


class AuditService:
    def __init__(self, db: Session) -> None:
        self.db = db

    def log_action(
        self,
        action: str,
        resource: str,
        actor: Profile | None = None,
        resource_id: str | None = None,
        details: Any = None,
        ip_address: str | None = None,
        user_agent: str | None = None,
        request_id: str | None = None,
    ) -> AuditLog:
        """
        Record an administrative action.

        action    — e.g. "product_created", "order_status_changed"
        resource  — e.g. "product", "order"
        actor     — the admin who performed the action
        details   — dict of what changed (before/after)
        """
        details_json: str | None = None
        if details is not None:
            try:
                details_json = json.dumps(details, default=str)
            except Exception:
                details_json = str(details)

        log = AuditLog(
            id=str(uuid.uuid4()),
            actor_id=actor.id if actor else None,
            actor_email=actor.email if actor else None,
            action=action,
            resource=resource,
            resource_id=resource_id,
            details=details_json,
            ip_address=ip_address,
            user_agent=user_agent,
            request_id=request_id,
        )
        self.db.add(log)
        # Don't commit here — let the caller's transaction handle it
        return log

    def list_logs(
        self,
        page: int = 1,
        limit: int = 50,
        action: str | None = None,
        resource: str | None = None,
        actor_id: str | None = None,
    ) -> tuple[list[AuditLog], int]:
        query = self.db.query(AuditLog)

        if action:
            query = query.filter(AuditLog.action == action)
        if resource:
            query = query.filter(AuditLog.resource == resource)
        if actor_id:
            query = query.filter(AuditLog.actor_id == actor_id)

        total = query.count()
        logs = (
            query.order_by(AuditLog.created_at.desc())
            .offset((page - 1) * limit)
            .limit(limit)
            .all()
        )
        return logs, total
