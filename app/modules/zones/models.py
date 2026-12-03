"""Service area persistence."""

from typing import TYPE_CHECKING

from sqlalchemy import BigInteger, CheckConstraint, Identity, String, true
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base

if TYPE_CHECKING:
    from app.modules.addresses.models import Address
    from app.modules.couriers.models import CourierProfile, CourierZone


class ServiceZone(Base):
    """Identify a stable district in the operating city."""

    __tablename__ = "service_zones"
    __table_args__ = (
        CheckConstraint("btrim(code) <> '' AND btrim(name) <> ''", name="nonempty_labels"),
    )

    id: Mapped[int] = mapped_column(BigInteger, Identity(), primary_key=True, nullable=False)
    code: Mapped[str] = mapped_column(String(30), nullable=False, unique=True)
    name: Mapped[str] = mapped_column(String(120), nullable=False)
    is_active: Mapped[bool] = mapped_column(nullable=False, server_default=true())

    courier_links: Mapped[list["CourierZone"]] = relationship(
        back_populates="zone", lazy="raise", passive_deletes="all"
    )
    couriers: Mapped[list["CourierProfile"]] = relationship(
        secondary="courier.courier_zones", back_populates="zones", viewonly=True, lazy="raise"
    )
    addresses: Mapped[list["Address"]] = relationship(
        back_populates="zone", lazy="raise", passive_deletes="all"
    )
