"""Схемы команд назначения курьеров и ответов с историей."""

from typing import Literal

from pydantic import AwareDatetime, ConfigDict

from app.common.enums import AssignmentEndReason
from app.common.pagination import PageQuery
from app.common.schemas import EntityId, ReadModel, RequestModel


class AssignCourier(RequestModel):
    """Идентификатор выбранного диспетчером курьера."""

    model_config = ConfigDict(json_schema_extra={"examples": [{"courier_id": 2}]})

    courier_id: EntityId


class ReassignCourier(RequestModel):
    """Идентификаторы ожидаемого назначения и нового курьера для безопасной замены."""

    model_config = ConfigDict(
        json_schema_extra={"examples": [{"expected_assignment_id": 315, "courier_id": 3}]}
    )

    expected_assignment_id: EntityId
    courier_id: EntityId


class UnassignCourier(RequestModel):
    """Идентификатор назначения, которое диспетчер хочет закрыть."""

    model_config = ConfigDict(json_schema_extra={"examples": [{"expected_assignment_id": 315}]})

    expected_assignment_id: EntityId


class AssignmentRead(ReadModel):
    """Период назначения, время забора и состояние закрытия."""

    model_config = ConfigDict(
        json_schema_extra={
            "examples": [
                {
                    "id": 315,
                    "order_id": 334,
                    "courier_id": 2,
                    "dispatcher_id": 1,
                    "assigned_at": "2026-12-12T12:05:00+03:00",
                    "picked_up_at": "2026-12-12T12:15:00+03:00",
                    "ended_at": "2026-12-12T13:00:00+03:00",
                    "end_reason": "FINISHED",
                }
            ]
        }
    )

    id: EntityId
    order_id: EntityId
    courier_id: EntityId
    dispatcher_id: EntityId
    assigned_at: AwareDatetime
    picked_up_at: AwareDatetime | None
    ended_at: AwareDatetime | None
    end_reason: AssignmentEndReason | None


class AssignmentQuery(PageQuery):
    """Фильтры и сортировка истории назначений."""

    active_only: bool = False
    sort: Literal["id", "assigned_at"] = "assigned_at"
