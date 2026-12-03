"""Load all mapped classes for Alembic and mapper configuration."""

from app.db.audit import AuditLog
from app.db.base import Base
from app.modules.addresses.models import Address
from app.modules.assignments.models import CourierAssignment
from app.modules.couriers.models import CourierProfile, CourierZone
from app.modules.deliveries.models import DeliveryAttempt
from app.modules.orders.models import DeliveryOrder, OrderStatusHistory, Parcel
from app.modules.service_levels.models import ServiceLevel
from app.modules.users.models import User
from app.modules.zones.models import ServiceZone

__all__ = [
    "Address",
    "AuditLog",
    "Base",
    "CourierAssignment",
    "CourierProfile",
    "CourierZone",
    "DeliveryAttempt",
    "DeliveryOrder",
    "OrderStatusHistory",
    "Parcel",
    "ServiceLevel",
    "ServiceZone",
    "User",
]
