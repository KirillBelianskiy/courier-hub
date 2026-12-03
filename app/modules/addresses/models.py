"""Address book entries with stable location fields."""

from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import (
    BigInteger,
    CheckConstraint,
    DateTime,
    ForeignKey,
    Identity,
    Index,
    String,
    func,
    text,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base

if TYPE_CHECKING:
    from app.modules.orders.models import DeliveryOrder
    from app.modules.users.models import User
    from app.modules.zones.models import ServiceZone


class Address(Base):
    """Store an address revision owned by a customer."""

    __tablename__ = "addresses"
    __table_args__ = (
        CheckConstraint("btrim(street) <> '' AND btrim(building) <> ''", name="nonempty_location"),
        CheckConstraint("archived_at IS NULL OR archived_at >= created_at", name="archive_time"),
        Index("ix_addresses_customer", "customer_id", "id"),
        Index("ix_addresses_zone", "zone_id"),
        Index(
            "ix_addresses_customer_active",
            "customer_id",
            "id",
            postgresql_where=text("archived_at IS NULL"),
        ),
    )

    id: Mapped[int] = mapped_column(BigInteger, Identity(), primary_key=True, nullable=False)
    customer_id: Mapped[int] = mapped_column(
        ForeignKey("courier.users.id", ondelete="RESTRICT", onupdate="RESTRICT"), nullable=False
    )
    zone_id: Mapped[int] = mapped_column(
        ForeignKey("courier.service_zones.id", ondelete="RESTRICT", onupdate="RESTRICT"),
        nullable=False,
    )
    street: Mapped[str] = mapped_column(String(120), nullable=False)
    building: Mapped[str] = mapped_column(String(30), nullable=False)
    unit: Mapped[str | None] = mapped_column(String(30), nullable=True)
    label: Mapped[str | None] = mapped_column(String(80), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )
    archived_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    customer: Mapped["User"] = relationship(back_populates="addresses", lazy="raise")
    zone: Mapped["ServiceZone"] = relationship(back_populates="addresses", lazy="raise")
    outgoing_orders: Mapped[list["DeliveryOrder"]] = relationship(
        back_populates="pickup_address",
        foreign_keys="DeliveryOrder.pickup_address_id",
        lazy="raise",
        passive_deletes="all",
    )
    incoming_orders: Mapped[list["DeliveryOrder"]] = relationship(
        back_populates="dropoff_address",
        foreign_keys="DeliveryOrder.dropoff_address_id",
        lazy="raise",
        passive_deletes="all",
    )
