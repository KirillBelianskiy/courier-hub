"""Courier pickup, successful delivery and return-confirmed failure DTOs."""

from typing import Annotated, Literal

from pydantic import AwareDatetime, StringConstraints

from app.common.enums import DeliveryOutcome
from app.common.pagination import PageQuery
from app.common.schemas import EntityId, ReadModel, RequestModel

FailureReason = Annotated[
    str, StringConstraints(strip_whitespace=True, min_length=1, max_length=500)
]


class DeliveryFailure(RequestModel):
    """Confirm a failed delivery after all parcels return to the sender."""

    failure_reason: FailureReason
    returned_to_sender: Literal[True]


class DeliveryAttemptRead(ReadModel):
    """Expose the terminal result and the actual assignment responsible for it."""

    id: EntityId
    order_id: EntityId
    assignment_id: EntityId
    outcome: DeliveryOutcome
    failure_reason: str | None
    finished_at: AwareDatetime


class DeliveryHistoryQuery(PageQuery):
    """Filter and sort terminal results credited to the acting courier."""

    outcome: DeliveryOutcome | None = None
    sort: Literal["id", "finished_at"] = "finished_at"
