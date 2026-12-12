"""Декларативные метаданные схемы courier в PostgreSQL."""

from sqlalchemy import Enum, MetaData
from sqlalchemy.orm import DeclarativeBase

from app.common.enums import (
    AssignmentEndReason,
    AuditAction,
    DeliveryOutcome,
    OrderStatus,
    UserRole,
)

DB_SCHEMA = "courier"


class Base(DeclarativeBase):
    """Базовый класс моделей с настройками схемы, ограничений и перечислений."""

    metadata = MetaData(
        schema=DB_SCHEMA,
        naming_convention={
            "ix": "ix_%(table_name)s_%(column_0_N_name)s",
            "uq": "uq_%(table_name)s_%(column_0_N_name)s",
            "ck": "ck_%(table_name)s_%(constraint_name)s",
            "fk": "fk_%(table_name)s_%(column_0_N_name)s_%(referred_table_name)s",
            "pk": "pk_%(table_name)s",
        },
    )
    type_annotation_map = {
        UserRole: Enum(UserRole, name="user_role", schema=DB_SCHEMA),
        OrderStatus: Enum(OrderStatus, name="order_status", schema=DB_SCHEMA),
        DeliveryOutcome: Enum(DeliveryOutcome, name="delivery_outcome", schema=DB_SCHEMA),
        AssignmentEndReason: Enum(
            AssignmentEndReason, name="assignment_end_reason", schema=DB_SCHEMA
        ),
        AuditAction: Enum(AuditAction, name="audit_action", schema=DB_SCHEMA),
    }
