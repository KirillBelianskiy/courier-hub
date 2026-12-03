"""Courier assignment commands and public history DTOs."""

from typing import Literal

from pydantic import AwareDatetime

from app.common.enums import AssignmentEndReason
from app.common.pagination import PageQuery
from app.common.schemas import EntityId, ReadModel, RequestModel


class AssignCourier(RequestModel):
    """Identify the courier chosen by the dispatcher."""

    courier_id: EntityId


class ReassignCourier(RequestModel):
    """Replace a specific active assignment to detect dispatcher races."""

    expected_assignment_id: EntityId
    courier_id: EntityId


class UnassignCourier(RequestModel):
    """Identify the active assignment the dispatcher intends to close."""

    expected_assignment_id: EntityId


class AssignmentRead(ReadModel):
    """Expose an assignment period and its pickup and closure state."""

    id: EntityId
    order_id: EntityId
    courier_id: EntityId
    dispatcher_id: EntityId
    assigned_at: AwareDatetime
    picked_up_at: AwareDatetime | None
    ended_at: AwareDatetime | None
    end_reason: AssignmentEndReason | None


class AssignmentQuery(PageQuery):
    """Sort assignment history or show the currently assigned work."""

    active_only: bool = False
    sort: Literal["id", "assigned_at"] = "assigned_at"
