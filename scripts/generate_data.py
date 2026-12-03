"""Declare reproducible, in-memory dataset generation contracts."""

from dataclasses import dataclass
from datetime import datetime
from enum import StrEnum
from random import Random
from typing import Annotated

from pydantic import AwareDatetime, BaseModel, Field

from app.modules.addresses.models import Address
from app.modules.assignments.models import CourierAssignment
from app.modules.couriers.models import CourierProfile, CourierZone
from app.modules.deliveries.models import DeliveryAttempt
from app.modules.orders.models import DeliveryOrder, Parcel
from app.modules.service_levels.models import ServiceLevel
from app.modules.users.models import User
from app.modules.zones.models import ServiceZone


class DatasetScale(StrEnum):
    """Select the functional or performance dataset."""

    STANDARD = "standard"
    LOAD = "load"


class GenerationPlan(BaseModel):
    """Specify repeatable counts, randomness and a fixed reference clock."""

    scale: DatasetScale
    seed: int
    reference_at: AwareDatetime
    standard_rows: Annotated[int, Field(ge=1_000)] = 1_000
    load_rows: Annotated[int, Field(ge=100_000)] = 100_000


@dataclass(slots=True)
class GeneratedDataset:
    """Hold detached records with synthetic identities for deterministic linkage."""

    users: list[User]
    zones: list[ServiceZone]
    service_levels: list[ServiceLevel]
    couriers: list[CourierProfile]
    courier_zones: list[CourierZone]
    addresses: list[Address]
    orders: list[DeliveryOrder]
    parcels: list[Parcel]
    assignments: list[CourierAssignment]
    attempts: list[DeliveryAttempt]


@dataclass(frozen=True, slots=True)
class ValidationIssue:
    """Describe a preflight validation failure tied to a record or dataset invariant."""

    entity: str
    synthetic_id: int | None
    message: str


def generate_users(rng: Random, *, count: int, reference_at: datetime) -> list[User]:
    """Generate customer, courier and dispatcher accounts with reproducible identities."""
    raise NotImplementedError


def generate_couriers(
    rng: Random, users: list[User], zones: list[ServiceZone]
) -> tuple[list[CourierProfile], list[CourierZone]]:
    """Generate courier profiles with valid zone coverage and availability."""
    raise NotImplementedError


def generate_addresses(
    rng: Random, users: list[User], zones: list[ServiceZone], *, count: int, reference_at: datetime
) -> list[Address]:
    """Generate owned address revisions with active and archived examples."""
    raise NotImplementedError


def generate_orders(
    rng: Random,
    addresses: list[Address],
    service_levels: list[ServiceLevel],
    *,
    count: int,
    reference_at: datetime,
) -> list[DeliveryOrder]:
    """Plan realistic order states and deadlines while retaining owned address references."""
    raise NotImplementedError


def generate_parcels(
    rng: Random, orders: list[DeliveryOrder], service_levels: list[ServiceLevel]
) -> list[Parcel]:
    """Produce parcel composition that stays within each selected weight limit."""
    raise NotImplementedError


def generate_assignments(
    rng: Random,
    orders: list[DeliveryOrder],
    addresses: list[Address],
    users: list[User],
    couriers: list[CourierProfile],
    memberships: list[CourierZone],
) -> list[CourierAssignment]:
    """Plan valid assignments, reassignment histories and active work."""
    raise NotImplementedError


def generate_delivery_attempts(
    rng: Random, orders: list[DeliveryOrder], assignments: list[CourierAssignment]
) -> list[DeliveryAttempt]:
    """Plan terminal outcomes and attribute each one to the actual courier assignment."""
    raise NotImplementedError


def generate_dataset(plan: GenerationPlan) -> GeneratedDataset:
    """Build the chosen dataset from the declared seed, reference time and row target."""
    raise NotImplementedError


def validate_generated_data(
    dataset: GeneratedDataset, plan: GenerationPlan
) -> list[ValidationIssue]:
    """Validate references, row targets, chronology and business scenarios before loading."""
    raise NotImplementedError
