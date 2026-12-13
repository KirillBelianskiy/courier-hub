"""Общие перечисления API и базы данных."""

from enum import StrEnum


class UserRole(StrEnum):
    """Роли учётных записей."""

    CUSTOMER = "CUSTOMER"
    COURIER = "COURIER"
    DISPATCHER = "DISPATCHER"


class OrderStatus(StrEnum):
    """Статусы заказа на доставку."""

    CREATED = "CREATED"
    ASSIGNED = "ASSIGNED"
    IN_TRANSIT = "IN_TRANSIT"
    DELIVERED = "DELIVERED"
    FAILED = "FAILED"
    CANCELLED = "CANCELLED"


class DeliveryOutcome(StrEnum):
    """Итоги попыток доставки."""

    DELIVERED = "DELIVERED"
    FAILED = "FAILED"


class AssignmentEndReason(StrEnum):
    """Причины закрытия назначения."""

    UNASSIGNED = "UNASSIGNED"
    REASSIGNED = "REASSIGNED"
    CANCELLED = "CANCELLED"
    FINISHED = "FINISHED"


class AuditAction(StrEnum):
    """Операции над строками, фиксируемые в журнале аудита."""

    INSERT = "INSERT"
    UPDATE = "UPDATE"
    DELETE = "DELETE"


class SortDirection(StrEnum):
    """Направление сортировки списка."""

    ASC = "asc"
    DESC = "desc"
