"""Модели профиля курьера и его зон."""

from typing import TYPE_CHECKING

from sqlalchemy import BigInteger, ForeignKey, Index, true
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base

if TYPE_CHECKING:
    from app.modules.assignments.models import CourierAssignment
    from app.modules.users.models import User
    from app.modules.zones.models import ServiceZone


class CourierProfile(Base):
    """Профиль курьера с признаком готовности принимать новые назначения."""

    __tablename__ = "courier_profiles"

    user_id: Mapped[int] = mapped_column(
        BigInteger,
        ForeignKey("courier.users.id", ondelete="RESTRICT", onupdate="RESTRICT"),
        primary_key=True,
        nullable=False,
    )
    is_available: Mapped[bool] = mapped_column(nullable=False, server_default=true())

    user: Mapped["User"] = relationship(back_populates="courier_profile", lazy="raise")
    zone_links: Mapped[list["CourierZone"]] = relationship(
        back_populates="courier", lazy="raise", passive_deletes="all"
    )
    zones: Mapped[list["ServiceZone"]] = relationship(
        secondary="courier.courier_zones",
        order_by="ServiceZone.id",
        back_populates="couriers",
        viewonly=True,
        lazy="raise",
    )
    assignments: Mapped[list["CourierAssignment"]] = relationship(
        back_populates="courier", lazy="raise", passive_deletes="all"
    )


class CourierZone(Base):
    """Связь курьера с одной зоной обслуживания."""

    __tablename__ = "courier_zones"
    __table_args__ = (Index("ix_courier_zones_zone_courier", "zone_id", "courier_id"),)

    courier_id: Mapped[int] = mapped_column(
        BigInteger,
        ForeignKey("courier.courier_profiles.user_id", ondelete="CASCADE", onupdate="RESTRICT"),
        primary_key=True,
        nullable=False,
    )
    zone_id: Mapped[int] = mapped_column(
        BigInteger,
        ForeignKey("courier.service_zones.id", ondelete="RESTRICT", onupdate="RESTRICT"),
        primary_key=True,
        nullable=False,
    )

    courier: Mapped["CourierProfile"] = relationship(back_populates="zone_links", lazy="raise")
    zone: Mapped["ServiceZone"] = relationship(back_populates="courier_links", lazy="raise")
