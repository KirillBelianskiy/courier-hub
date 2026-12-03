"""Shared API and database enumerations."""

from enum import StrEnum


class UserRole(StrEnum):
    """Application roles carried by accounts."""

    CUSTOMER = "CUSTOMER"
    COURIER = "COURIER"
    DISPATCHER = "DISPATCHER"


class OrderStatus(StrEnum):
    """Persisted states of a delivery order."""

    CREATED = "CREATED"
    ASSIGNED = "ASSIGNED"
    IN_TRANSIT = "IN_TRANSIT"
    DELIVERED = "DELIVERED"
    FAILED = "FAILED"
    CANCELLED = "CANCELLED"


class DeliveryOutcome(StrEnum):
    """Terminal outcomes recorded for attempts."""

    DELIVERED = "DELIVERED"
    FAILED = "FAILED"


class AssignmentEndReason(StrEnum):
    """Reasons for closing an assignment."""

    UNASSIGNED = "UNASSIGNED"
    REASSIGNED = "REASSIGNED"
    CANCELLED = "CANCELLED"
    FINISHED = "FINISHED"


class AuditAction(StrEnum):
    """Row-level operations captured in the audit log."""

    INSERT = "INSERT"
    UPDATE = "UPDATE"
    DELETE = "DELETE"


class SortDirection(StrEnum):
    """Direction of a collection sort."""

    ASC = "asc"
    DESC = "desc"
