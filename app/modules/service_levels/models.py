"""Delivery service level persistence."""

from decimal import Decimal
from typing import TYPE_CHECKING

from sqlalchemy import BigInteger, CheckConstraint, Identity, Integer, Numeric, String, true
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base

if TYPE_CHECKING:
    from app.modules.orders.models import DeliveryOrder


class ServiceLevel(Base):
    """Define the weight limit and promised delivery duration of an offered service."""

    __tablename__ = "service_levels"
    __table_args__ = (
        CheckConstraint("max_weight_kg > 0 AND max_weight_kg <= 999999.999", name="finite_weight"),
        CheckConstraint("sla_minutes BETWEEN 1 AND 525600", name="sla_range"),
        CheckConstraint("btrim(code) <> '' AND btrim(name) <> ''", name="nonempty_labels"),
    )

    id: Mapped[int] = mapped_column(BigInteger, Identity(), primary_key=True, nullable=False)
    code: Mapped[str] = mapped_column(String(30), nullable=False, unique=True)
    name: Mapped[str] = mapped_column(String(120), nullable=False)
    max_weight_kg: Mapped[Decimal] = mapped_column(Numeric(9, 3), nullable=False)
    sla_minutes: Mapped[int] = mapped_column(Integer, nullable=False)
    is_active: Mapped[bool] = mapped_column(nullable=False, server_default=true())

    orders: Mapped[list["DeliveryOrder"]] = relationship(
        back_populates="service_level", lazy="raise", passive_deletes="all"
    )
