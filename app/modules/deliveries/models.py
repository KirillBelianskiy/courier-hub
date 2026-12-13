"""Модель итогового результата доставки."""

from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import (
    BigInteger,
    CheckConstraint,
    DateTime,
    ForeignKey,
    ForeignKeyConstraint,
    Identity,
    Index,
    String,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.common.enums import DeliveryOutcome
from app.db.base import Base

if TYPE_CHECKING:
    from app.modules.assignments.models import CourierAssignment
    from app.modules.orders.models import DeliveryOrder


class DeliveryAttempt(Base):
    """Единственный итог доставки со ссылкой на назначение фактического исполнителя."""

    __tablename__ = "delivery_attempts"
    __table_args__ = (
        Index("ix_attempts_finished_at", "finished_at", "id"),
        UniqueConstraint("order_id"),
        UniqueConstraint("assignment_id"),
        ForeignKeyConstraint(
            ("assignment_id", "order_id"),
            ("courier.courier_assignments.id", "courier.courier_assignments.order_id"),
            name="fk_delivery_attempts_assignment_order",
            ondelete="RESTRICT",
            onupdate="RESTRICT",
        ),
        CheckConstraint(
            "(outcome = 'DELIVERED' AND failure_reason IS NULL) OR "
            "(outcome = 'FAILED' AND failure_reason IS NOT NULL "
            "AND failure_reason ~ '[^[:space:]]')",
            name="reason_matches_outcome",
        ),
    )

    id: Mapped[int] = mapped_column(BigInteger, Identity(), primary_key=True, nullable=False)
    order_id: Mapped[int] = mapped_column(
        ForeignKey("courier.delivery_orders.id", ondelete="RESTRICT", onupdate="RESTRICT"),
        nullable=False,
    )
    assignment_id: Mapped[int] = mapped_column(BigInteger, nullable=False)
    outcome: Mapped[DeliveryOutcome] = mapped_column(nullable=False)
    failure_reason: Mapped[str | None] = mapped_column(String(500), nullable=True)
    finished_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)

    order: Mapped["DeliveryOrder"] = relationship(back_populates="delivery_attempt", lazy="raise")
    assignment: Mapped["CourierAssignment"] = relationship(
        back_populates="delivery_attempt",
        foreign_keys=[assignment_id],
        viewonly=True,
        lazy="raise",
    )
