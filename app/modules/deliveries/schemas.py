"""Courier pickup, successful delivery and return-confirmed failure DTOs."""

from typing import Annotated, Literal

from pydantic import AwareDatetime, ConfigDict, StringConstraints, field_validator

from app.common.enums import DeliveryOutcome
from app.common.pagination import PageQuery
from app.common.schemas import EntityId, ReadModel, RequestModel

FailureReason = Annotated[
    str, StringConstraints(strip_whitespace=True, min_length=1, max_length=500)
]


class DeliveryFailure(RequestModel):
    """Confirm a failed delivery after all parcels return to the sender."""

    model_config = ConfigDict(
        json_schema_extra={
            "examples": [{"failure_reason": "Получатель отсутствует", "returned_to_sender": True}]
        }
    )

    failure_reason: FailureReason
    returned_to_sender: Literal[True]

    @field_validator("returned_to_sender", mode="before")
    @classmethod
    def require_confirmation(cls, value: object) -> Literal[True]:
        """Only JSON true confirms the physical return of the parcels."""
        if value is not True:
            raise ValueError("Confirm the return with true")
        return True


class DeliveryAttemptRead(ReadModel):
    """Expose the terminal result and the actual assignment responsible for it."""

    model_config = ConfigDict(
        json_schema_extra={
            "examples": [
                {
                    "id": 290,
                    "order_id": 334,
                    "assignment_id": 315,
                    "outcome": "FAILED",
                    "failure_reason": "Получатель отсутствует",
                    "finished_at": "2026-12-12T13:00:00+03:00",
                }
            ]
        }
    )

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
