"""Модель учётной записи пользователя."""

from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import BigInteger, CheckConstraint, DateTime, Identity, String, func, true
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.common.enums import UserRole
from app.db.base import Base

if TYPE_CHECKING:
    from app.modules.addresses.models import Address
    from app.modules.assignments.models import CourierAssignment
    from app.modules.couriers.models import CourierProfile


class User(Base):
    """Учётная запись с данными для входа и прикладной ролью."""

    __tablename__ = "users"
    __table_args__ = (
        CheckConstraint("email = lower(btrim(email)) AND email <> ''", name="normalized_email"),
        CheckConstraint("btrim(full_name) <> ''", name="nonempty_name"),
    )

    id: Mapped[int] = mapped_column(BigInteger, Identity(), primary_key=True, nullable=False)
    email: Mapped[str] = mapped_column(String(254), nullable=False, unique=True)
    full_name: Mapped[str] = mapped_column(String(120), nullable=False)
    password_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    role: Mapped[UserRole] = mapped_column(nullable=False)
    is_active: Mapped[bool] = mapped_column(nullable=False, server_default=true())
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )

    courier_profile: Mapped["CourierProfile | None"] = relationship(
        back_populates="user", lazy="raise", passive_deletes="all"
    )
    addresses: Mapped[list["Address"]] = relationship(
        back_populates="customer", lazy="raise", passive_deletes="all"
    )
    dispatched_assignments: Mapped[list["CourierAssignment"]] = relationship(
        back_populates="dispatcher", lazy="raise", passive_deletes="all"
    )
