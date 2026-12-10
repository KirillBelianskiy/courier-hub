"""Audit storage shared by the audited business modules."""

from datetime import datetime
from typing import TYPE_CHECKING, Any

from sqlalchemy import (
    BigInteger,
    CheckConstraint,
    DateTime,
    ForeignKey,
    Identity,
    Index,
    String,
    func,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.common.enums import AuditAction
from app.db.base import Base

if TYPE_CHECKING:
    from app.modules.users.models import User


class AuditLog(Base):
    """Store operation, actor, timestamp and relevant row versions."""

    __tablename__ = "audit_log"
    __table_args__ = (
        CheckConstraint(
            "entity IN ('delivery_orders', 'courier_assignments')", name="audited_entity"
        ),
        CheckConstraint(
            "(action = 'INSERT' AND before_state IS NULL AND after_state IS NOT NULL) OR "
            "(action = 'UPDATE' AND before_state IS NOT NULL AND after_state IS NOT NULL) OR "
            "(action = 'DELETE' AND before_state IS NOT NULL AND after_state IS NULL)",
            name="states_match_action",
        ),
        Index("ix_audit_log_entity_record", "entity", "entity_id", "id"),
    )

    id: Mapped[int] = mapped_column(BigInteger, Identity(), primary_key=True, nullable=False)
    entity: Mapped[str] = mapped_column(String(30), nullable=False)
    entity_id: Mapped[int] = mapped_column(BigInteger, nullable=False)
    action: Mapped[AuditAction] = mapped_column(nullable=False)
    actor_id: Mapped[int | None] = mapped_column(
        ForeignKey("courier.users.id", ondelete="RESTRICT", onupdate="RESTRICT"), nullable=True
    )
    changed_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.clock_timestamp()
    )
    before_state: Mapped[dict[str, Any] | None] = mapped_column(
        JSONB(none_as_null=True), nullable=True
    )
    after_state: Mapped[dict[str, Any] | None] = mapped_column(
        JSONB(none_as_null=True), nullable=True
    )

    actor: Mapped["User | None"] = relationship(lazy="raise")
