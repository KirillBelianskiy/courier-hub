"""Delivery orders, parcel composition and order status history."""

from datetime import datetime
from decimal import Decimal
from typing import TYPE_CHECKING

from sqlalchemy import (
    BigInteger,
    CheckConstraint,
    DateTime,
    ForeignKey,
    Identity,
    Index,
    Integer,
    Numeric,
    String,
    UniqueConstraint,
    func,
    text,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.common.enums import OrderStatus
from app.db.base import Base

if TYPE_CHECKING:
    from app.modules.addresses.models import Address
    from app.modules.assignments.models import CourierAssignment
    from app.modules.deliveries.models import DeliveryAttempt
    from app.modules.service_levels.models import ServiceLevel
    from app.modules.users.models import User


class DeliveryOrder(Base):
    """Store the customer request, its fixed route and the current status."""

    __tablename__ = "delivery_orders"
    __table_args__ = (
        Index(
            "ix_orders_pending_due", "due_at", "id", postgresql_where=text("status = 'CREATED'")
        ),
        CheckConstraint("btrim(recipient_name) <> ''", name="recipient_name"),
        CheckConstraint("recipient_phone ~ '^[+]?[0-9]{7,15}$'", name="recipient_phone"),
        CheckConstraint("due_at > created_at", name="due_after_creation"),
        Index("ix_orders_pickup_address", "pickup_address_id"),
        Index("ix_orders_dropoff_address", "dropoff_address_id"),
        Index("ix_orders_service_level", "service_level_id"),
    )

    id: Mapped[int] = mapped_column(BigInteger, Identity(), primary_key=True, nullable=False)
    pickup_address_id: Mapped[int] = mapped_column(
        ForeignKey("courier.addresses.id", ondelete="RESTRICT", onupdate="RESTRICT"),
        nullable=False,
    )
    dropoff_address_id: Mapped[int] = mapped_column(
        ForeignKey("courier.addresses.id", ondelete="RESTRICT", onupdate="RESTRICT"),
        nullable=False,
    )
    service_level_id: Mapped[int] = mapped_column(
        ForeignKey("courier.service_levels.id", ondelete="RESTRICT", onupdate="RESTRICT"),
        nullable=False,
    )
    recipient_name: Mapped[str] = mapped_column(String(120), nullable=False)
    recipient_phone: Mapped[str] = mapped_column(String(16), nullable=False)
    status: Mapped[OrderStatus] = mapped_column(nullable=False, server_default=text("'CREATED'"))
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )
    due_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)

    pickup_address: Mapped["Address"] = relationship(
        back_populates="outgoing_orders",
        foreign_keys=[pickup_address_id],
        lazy="raise",
    )
    dropoff_address: Mapped["Address"] = relationship(
        back_populates="incoming_orders",
        foreign_keys=[dropoff_address_id],
        lazy="raise",
    )
    service_level: Mapped["ServiceLevel"] = relationship(back_populates="orders", lazy="raise")
    parcels: Mapped[list["Parcel"]] = relationship(
        back_populates="order", order_by="Parcel.position", lazy="raise", passive_deletes="all"
    )
    assignments: Mapped[list["CourierAssignment"]] = relationship(
        back_populates="order", lazy="raise", passive_deletes="all"
    )
    delivery_attempt: Mapped["DeliveryAttempt | None"] = relationship(
        back_populates="order", lazy="raise", passive_deletes="all"
    )
    status_history: Mapped[list["OrderStatusHistory"]] = relationship(
        back_populates="order", lazy="raise", passive_deletes="all"
    )


class Parcel(Base):
    """Describe a numbered package within an order."""

    __tablename__ = "parcels"
    __table_args__ = (
        UniqueConstraint("order_id", "position"),
        CheckConstraint("position > 0", name="positive_position"),
        CheckConstraint("weight_kg > 0 AND weight_kg <= 999999.999", name="finite_weight"),
        CheckConstraint("btrim(description) <> ''", name="nonempty_description"),
    )

    id: Mapped[int] = mapped_column(BigInteger, Identity(), primary_key=True, nullable=False)
    order_id: Mapped[int] = mapped_column(
        ForeignKey("courier.delivery_orders.id", ondelete="RESTRICT", onupdate="RESTRICT"),
        nullable=False,
    )
    position: Mapped[int] = mapped_column(Integer, nullable=False)
    description: Mapped[str] = mapped_column(String(250), nullable=False)
    weight_kg: Mapped[Decimal] = mapped_column(Numeric(9, 3), nullable=False)

    order: Mapped["DeliveryOrder"] = relationship(back_populates="parcels", lazy="raise")


class OrderStatusHistory(Base):
    """Record the initial state and each subsequent order status change."""

    __tablename__ = "order_status_history"
    __table_args__ = (
        CheckConstraint(
            "(previous_status IS NULL AND new_status = 'CREATED') OR "
            "(previous_status IS NOT NULL AND previous_status <> new_status)",
            name="initial_or_changed_status",
        ),
        Index("ix_order_status_history_order_id_id", "order_id", "id"),
    )

    id: Mapped[int] = mapped_column(BigInteger, Identity(), primary_key=True, nullable=False)
    order_id: Mapped[int] = mapped_column(
        ForeignKey("courier.delivery_orders.id", ondelete="RESTRICT", onupdate="RESTRICT"),
        nullable=False,
    )
    actor_id: Mapped[int | None] = mapped_column(
        ForeignKey("courier.users.id", ondelete="RESTRICT", onupdate="RESTRICT"), nullable=True
    )
    previous_status: Mapped[OrderStatus | None] = mapped_column(nullable=True)
    new_status: Mapped[OrderStatus] = mapped_column(nullable=False)
    changed_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )

    order: Mapped["DeliveryOrder"] = relationship(back_populates="status_history", lazy="raise")
    actor: Mapped["User | None"] = relationship(lazy="raise")
