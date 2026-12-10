"""Courier assignment history."""

from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import (
    BigInteger,
    CheckConstraint,
    DateTime,
    ForeignKey,
    Identity,
    Index,
    UniqueConstraint,
    func,
    text,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.common.enums import AssignmentEndReason
from app.db.base import Base

if TYPE_CHECKING:
    from app.modules.couriers.models import CourierProfile
    from app.modules.deliveries.models import DeliveryAttempt
    from app.modules.orders.models import DeliveryOrder
    from app.modules.users.models import User


class CourierAssignment(Base):
    """Record one period of responsibility for an order."""

    __tablename__ = "courier_assignments"
    __table_args__ = (
        Index(
            "ix_assignments_active_time",
            "assigned_at",
            "id",
            postgresql_where=text("ended_at IS NULL"),
        ),
        UniqueConstraint("id", "order_id"),
        CheckConstraint("(ended_at IS NULL) = (end_reason IS NULL)", name="end_time_and_reason"),
        CheckConstraint("ended_at IS NULL OR ended_at >= assigned_at", name="end_time_order"),
        CheckConstraint(
            "picked_up_at IS NULL OR picked_up_at >= assigned_at", name="pickup_time_order"
        ),
        CheckConstraint(
            "ended_at IS NULL OR "
            "(picked_up_at IS NULL AND end_reason <> 'FINISHED') OR "
            "(picked_up_at IS NOT NULL AND end_reason = 'FINISHED' AND ended_at >= picked_up_at)",
            name="end_after_pickup",
        ),
        Index(
            "uq_assignments_active_order",
            "order_id",
            unique=True,
            postgresql_where=text("ended_at IS NULL"),
        ),
        Index(
            "uq_assignments_active_courier",
            "courier_id",
            unique=True,
            postgresql_where=text("ended_at IS NULL"),
        ),
        Index("ix_assignments_order_history", "order_id", "id"),
        Index("ix_assignments_courier_history", "courier_id", "id"),
    )

    id: Mapped[int] = mapped_column(BigInteger, Identity(), primary_key=True, nullable=False)
    order_id: Mapped[int] = mapped_column(
        ForeignKey("courier.delivery_orders.id", ondelete="RESTRICT", onupdate="RESTRICT"),
        nullable=False,
    )
    courier_id: Mapped[int] = mapped_column(
        ForeignKey("courier.courier_profiles.user_id", ondelete="RESTRICT", onupdate="RESTRICT"),
        nullable=False,
    )
    dispatcher_id: Mapped[int] = mapped_column(
        ForeignKey("courier.users.id", ondelete="RESTRICT", onupdate="RESTRICT"), nullable=False
    )
    assigned_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )
    picked_up_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    ended_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    end_reason: Mapped[AssignmentEndReason | None] = mapped_column(nullable=True)

    order: Mapped["DeliveryOrder"] = relationship(back_populates="assignments", lazy="raise")
    courier: Mapped["CourierProfile"] = relationship(back_populates="assignments", lazy="raise")
    dispatcher: Mapped["User"] = relationship(
        back_populates="dispatched_assignments", lazy="raise"
    )
    delivery_attempt: Mapped["DeliveryAttempt | None"] = relationship(
        back_populates="assignment",
        foreign_keys="DeliveryAttempt.assignment_id",
        viewonly=True,
        lazy="raise",
    )
