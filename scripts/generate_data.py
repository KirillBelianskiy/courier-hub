"""Declare reproducible, in-memory dataset generation contracts."""

from collections import defaultdict
from dataclasses import dataclass
from datetime import datetime, timedelta
from decimal import Decimal
from enum import StrEnum
from random import Random
from typing import Annotated

from pydantic import AwareDatetime, BaseModel, Field, SecretStr

from app.common.enums import AssignmentEndReason, DeliveryOutcome, OrderStatus, UserRole
from app.modules.addresses.models import Address
from app.modules.assignments.models import CourierAssignment
from app.modules.auth.service import PASSWORD_HASH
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
    courier_count = min(300, max(8, count // 10))
    users = [
        User(
            id=1,
            email="dispatcher@example.com",
            full_name="Demo Dispatcher",
            password_hash="!",
            role=UserRole.DISPATCHER,
            is_active=True,
            created_at=reference_at - timedelta(days=450),
        )
    ]
    for index in range(2, count + 2):
        role = UserRole.COURIER if index <= courier_count + 1 else UserRole.CUSTOMER
        tag = "courier" if role == UserRole.COURIER else "customer"
        number = index - 1 if tag == "courier" else index - courier_count - 1
        email = f"{tag}{number}@example.com"
        users.append(
            User(
                id=index,
                email=email,
                full_name=f"Demo {tag.title()} {number}",
                password_hash="!",
                role=role,
                is_active=True,
                created_at=reference_at - timedelta(days=400 + rng.randrange(50)),
            )
        )
    return users


def generate_couriers(
    rng: Random, users: list[User], zones: list[ServiceZone]
) -> tuple[list[CourierProfile], list[CourierZone]]:
    """Generate courier profiles with valid zone coverage and availability."""
    profiles = [
        CourierProfile(user_id=user.id, is_available=True)
        for user in users
        if user.role == UserRole.COURIER
    ]
    memberships: list[CourierZone] = []
    for i, courier in enumerate(profiles):
        covered = zones if i < max(4, len(profiles) // 2) else rng.sample(zones, k=2)
        memberships.extend(CourierZone(courier_id=courier.user_id, zone_id=z.id) for z in covered)
    return profiles, memberships


def generate_addresses(
    rng: Random, users: list[User], zones: list[ServiceZone], *, count: int, reference_at: datetime
) -> list[Address]:
    """Generate owned address revisions with active and archived examples."""
    customers = [user for user in users if user.role == UserRole.CUSTOMER]
    streets = ("Центральная", "Парковая", "Лесная", "Садовая", "Набережная")
    return [
        Address(
            id=i + 1,
            customer_id=customers[i % len(customers)].id,
            zone_id=rng.choice(zones).id,
            street=rng.choice(streets),
            building=str(rng.randrange(1, 200)),
            unit=str(rng.randrange(1, 50)),
            label=None,
            created_at=reference_at - timedelta(days=370),
            archived_at=(
                reference_at - timedelta(days=1)
                if i >= 2 * len(customers) and i % 4 == 0
                else None
            ),
        )
        for i in range(max(count, 3 * len(customers)))
    ]


def generate_orders(
    rng: Random,
    addresses: list[Address],
    service_levels: list[ServiceLevel],
    *,
    count: int,
    reference_at: datetime,
) -> list[DeliveryOrder]:
    """Plan realistic order states and deadlines while retaining owned address references."""
    owned: dict[int, list[Address]] = defaultdict(list)
    active = [address for address in addresses if address.archived_at is None]
    for address in active:
        owned[address.customer_id].append(address)
    states = list(OrderStatus)
    orders = []
    for i in range(count):
        pickup = rng.choice(active)
        dropoff = rng.choice([a for a in owned[pickup.customer_id] if a.id != pickup.id])
        level = rng.choice(service_levels)
        # Keep open work small enough to reserve distinct couriers.
        if i < min(90, max(12, count // 80)):
            status = OrderStatus.ASSIGNED if i % 2 else OrderStatus.IN_TRANSIT
            created = reference_at - timedelta(minutes=90 + i * 5)
        else:
            status = rng.choices(states, weights=(2, 0, 0, 76, 12, 10))[0]
            created = reference_at - timedelta(
                days=rng.randrange(2, 366), minutes=rng.randrange(1440)
            )
        orders.append(
            DeliveryOrder(
                id=i + 1,
                pickup_address_id=pickup.id,
                dropoff_address_id=dropoff.id,
                recipient_name=f"Получатель {i + 1}",
                recipient_phone=f"+7999{(i + 1) % 10_000_000:07d}",
                service_level_id=level.id,
                status=status,
                created_at=created,
                due_at=created + timedelta(minutes=level.sla_minutes),
            )
        )
    return orders


def generate_parcels(
    rng: Random, orders: list[DeliveryOrder], service_levels: list[ServiceLevel]
) -> list[Parcel]:
    """Produce parcel composition that stays within each selected weight limit."""
    levels = {item.id: item for item in service_levels}
    parcels: list[Parcel] = []
    for order in orders:
        count = rng.randint(1, 3)
        limit = int(levels[order.service_level_id].max_weight_kg * 1000) // count
        for position in range(1, count + 1):
            parcels.append(
                Parcel(
                    id=len(parcels) + 1,
                    order_id=order.id,
                    position=position,
                    weight_kg=Decimal(rng.randint(50, limit)) / 1000,
                    description=rng.choice(("Книги", "Одежда", "Документы", "Аксессуары")),
                )
            )
    return parcels


def generate_assignments(
    rng: Random,
    orders: list[DeliveryOrder],
    addresses: list[Address],
    users: list[User],
    couriers: list[CourierProfile],
    memberships: list[CourierZone],
) -> list[CourierAssignment]:
    """Plan valid assignments, reassignment histories and active work."""
    zone_by_address = {a.id: a.zone_id for a in addresses}
    members: dict[int, set[int]] = defaultdict(set)
    for membership in memberships:
        members[membership.courier_id].add(membership.zone_id)
    dispatcher = next(user for user in users if user.role == UserRole.DISPATCHER)
    reserved: set[int] = set()
    free_at: dict[int, datetime] = {}
    rows: list[CourierAssignment] = []
    for order in sorted(orders, key=lambda o: o.created_at):
        if order.status == OrderStatus.CREATED or (
            order.status == OrderStatus.CANCELLED and rng.random() < 0.8
        ):
            continue
        start_at = order.created_at + timedelta(minutes=5)
        zones = {
            zone_by_address[order.pickup_address_id],
            zone_by_address[order.dropoff_address_id],
        }
        eligible = [
            c.user_id
            for c in couriers
            if (
                c.user_id not in (2, 3)
                or order.status not in (OrderStatus.ASSIGNED, OrderStatus.IN_TRANSIT)
            )
            and zones <= members[c.user_id]
            and c.user_id not in reserved
            and free_at.get(c.user_id, start_at) <= start_at
        ]
        if not eligible:
            order.status = OrderStatus.CREATED
            continue
        courier = rng.choice(eligible)
        if len(eligible) > 1 and rng.random() < 0.10:
            prior = rng.choice([c for c in eligible if c != courier])
            free_at[prior] = start_at + timedelta(minutes=3)
            rows.append(
                CourierAssignment(
                    id=len(rows) + 1,
                    order_id=order.id,
                    courier_id=prior,
                    dispatcher_id=dispatcher.id,
                    assigned_at=start_at,
                    picked_up_at=None,
                    ended_at=free_at[prior],
                    end_reason=AssignmentEndReason.REASSIGNED,
                )
            )
            start_at += timedelta(minutes=3)
        picked = (
            start_at + timedelta(minutes=10)
            if order.status in (OrderStatus.IN_TRANSIT, OrderStatus.DELIVERED, OrderStatus.FAILED)
            else None
        )
        ended: datetime | None
        reason: AssignmentEndReason | None
        if order.status in (OrderStatus.DELIVERED, OrderStatus.FAILED):
            assert picked is not None
            ended = picked + timedelta(minutes=rng.randint(10, 210))
            reason = AssignmentEndReason.FINISHED
        elif order.status == OrderStatus.CANCELLED:
            ended = start_at + timedelta(minutes=5)
            reason = AssignmentEndReason.CANCELLED
        else:
            ended = None
            reason = None
        if ended is None:
            reserved.add(courier)
        else:
            free_at[courier] = ended
        rows.append(
            CourierAssignment(
                id=len(rows) + 1,
                order_id=order.id,
                courier_id=courier,
                dispatcher_id=dispatcher.id,
                assigned_at=start_at,
                picked_up_at=picked,
                ended_at=ended,
                end_reason=reason,
            )
        )
    return rows


def generate_delivery_attempts(
    rng: Random, orders: list[DeliveryOrder], assignments: list[CourierAssignment]
) -> list[DeliveryAttempt]:
    """Plan terminal outcomes and attribute each one to the actual courier assignment."""
    by_order = {o.id: o for o in orders}
    rows: list[DeliveryAttempt] = []
    for assignment in assignments:
        if assignment.end_reason != AssignmentEndReason.FINISHED:
            continue
        outcome = DeliveryOutcome(by_order[assignment.order_id].status.value)
        rows.append(
            DeliveryAttempt(
                id=len(rows) + 1,
                order_id=assignment.order_id,
                assignment_id=assignment.id,
                outcome=outcome,
                failure_reason=rng.choice(("Получатель отсутствовал", "Отказ получателя"))
                if outcome == DeliveryOutcome.FAILED
                else None,
                finished_at=assignment.ended_at,
            )
        )
    return rows


def generate_dataset(plan: GenerationPlan) -> GeneratedDataset:
    """Build the chosen dataset from the declared seed, reference time and row target."""
    rng = Random(plan.seed)
    target = target_rows(plan)
    users = generate_users(rng, count=max(24, target // 40), reference_at=plan.reference_at)
    zones = [
        ServiceZone(id=i, code=f"D{i}", name=name, is_active=True)
        for i, name in enumerate(("Центр", "Север", "Восток", "Юг", "Запад", "Промзона"), 1)
    ]
    levels = [
        ServiceLevel(
            id=i,
            code=code,
            name=name,
            max_weight_kg=Decimal(weight),
            sla_minutes=sla,
            is_active=True,
        )
        for i, (code, name, weight, sla) in enumerate(
            (
                ("express", "Экспресс", 5, 45),
                ("regular", "Обычная", 20, 120),
                ("cargo", "Крупная", 60, 240),
            ),
            1,
        )
    ]
    couriers, memberships = generate_couriers(rng, users, zones)
    addresses = generate_addresses(
        rng, users, zones, count=max(32, target // 20), reference_at=plan.reference_at
    )
    orders = generate_orders(
        rng, addresses, levels, count=target // 3, reference_at=plan.reference_at
    )
    parcels = generate_parcels(rng, orders, levels)
    assignments = generate_assignments(rng, orders, addresses, users, couriers, memberships)
    attempts = generate_delivery_attempts(rng, orders, assignments)
    return GeneratedDataset(
        users,
        zones,
        levels,
        couriers,
        memberships,
        addresses,
        orders,
        parcels,
        assignments,
        attempts,
    )


def validate_generated_data(
    dataset: GeneratedDataset, plan: GenerationPlan
) -> list[ValidationIssue]:
    """Validate references, row targets, chronology and business scenarios before loading."""
    issues: list[ValidationIssue] = []

    def add(entity: str, identifier: int | None, why: str) -> None:
        issues.append(ValidationIssue(entity, identifier, why))

    if dataset_row_count(dataset) < target_rows(plan):
        add("dataset", None, "Insufficient operational rows")
    orders = {o.id: o for o in dataset.orders}
    addresses = {a.id: a for a in dataset.addresses}
    levels = {s.id: s for s in dataset.service_levels}
    zones = {z.id for z in dataset.zones}
    users = {u.id: u.role for u in dataset.users}
    couriers = {c.user_id for c in dataset.couriers}
    route_access = {(z.courier_id, z.zone_id) for z in dataset.courier_zones}
    parcel_weights: dict[int, Decimal] = defaultdict(Decimal)
    positions: set[tuple[int, int]] = set()
    for parcel in dataset.parcels:
        key = (parcel.order_id, parcel.position)
        if parcel.order_id not in orders or parcel.weight_kg <= 0 or key in positions:
            add("parcels", parcel.id, "Invalid parent, weight, or position")
        positions.add(key)
        parcel_weights[parcel.order_id] += parcel.weight_kg
    for address in addresses.values():
        if users.get(address.customer_id) != UserRole.CUSTOMER or address.zone_id not in zones:
            add("addresses", address.id, "Unknown owner or zone")
    for order in orders.values():
        p, d = addresses.get(order.pickup_address_id), addresses.get(order.dropoff_address_id)
        level = levels.get(order.service_level_id)
        if (
            p is None
            or d is None
            or p.customer_id != d.customer_id
            or level is None
            or not 0 < parcel_weights[order.id] <= level.max_weight_kg
            or order.due_at != order.created_at + timedelta(minutes=level.sla_minutes)
        ):
            add("delivery_orders", order.id, "Invalid route, composition, or deadline")
    for courier_id, zone_id in route_access:
        if (
            courier_id not in couriers
            or users.get(courier_id) != UserRole.COURIER
            or zone_id not in zones
        ):
            add("courier_zones", courier_id, "Unknown courier or zone")
    assignments = {a.id: a for a in dataset.assignments}
    if len(assignments) != len(dataset.assignments):
        add("courier_assignments", None, "Duplicate assignment ID")
    active_orders: set[int] = set()
    reserved_until: dict[tuple[str, int], datetime | None] = {}
    for assignment in sorted(dataset.assignments, key=lambda a: (a.assigned_at, a.id)):
        linked_order = orders.get(assignment.order_id)
        if (
            linked_order is None
            or assignment.courier_id not in couriers
            or users.get(assignment.dispatcher_id) != UserRole.DISPATCHER
        ):
            add("courier_assignments", assignment.id, "Unknown participant or order")
            continue
        route = [
            addresses.get(linked_order.pickup_address_id),
            addresses.get(linked_order.dropoff_address_id),
        ]
        if any(a is None or (assignment.courier_id, a.zone_id) not in route_access for a in route):
            add("courier_assignments", assignment.id, "Courier does not cover route")
        picked = assignment.picked_up_at
        ended = assignment.ended_at
        if (
            assignment.assigned_at < linked_order.created_at
            or (picked is not None and picked < assignment.assigned_at)
            or (ended is not None and ended < (picked or assignment.assigned_at))
            or (ended is None) != (assignment.end_reason is None)
        ):
            add("courier_assignments", assignment.id, "Invalid assignment timeline")
        for kind, identifier in (
            ("order", assignment.order_id),
            ("courier", assignment.courier_id),
        ):
            # An open reservation has no end. Exact handovers at ended_at are allowed.
            previous_end = reserved_until.get((kind, identifier), assignment.assigned_at)
            if previous_end is None or previous_end > assignment.assigned_at:
                add("courier_assignments", assignment.id, f"Overlapping {kind} reservations")
            reserved_until[kind, identifier] = ended
        if ended is None:
            if (picked is not None) != (linked_order.status == OrderStatus.IN_TRANSIT):
                add("courier_assignments", assignment.id, "Pickup does not match order state")
            active_orders.add(assignment.order_id)
    attempt_orders: set[int] = set()
    for attempt in dataset.attempts:
        linked_assignment = assignments.get(attempt.assignment_id)
        attempt_order = orders.get(attempt.order_id)
        if (
            linked_assignment is None
            or attempt_order is None
            or linked_assignment.order_id != attempt_order.id
            or linked_assignment.end_reason != AssignmentEndReason.FINISHED
            or linked_assignment.ended_at != attempt.finished_at
            or linked_assignment.picked_up_at is None
            or attempt.outcome.value != attempt_order.status.value
            or attempt.order_id in attempt_orders
        ):
            add("delivery_attempts", attempt.id, "Invalid terminal outcome")
        attempt_orders.add(attempt.order_id)
    for order in orders.values():
        if (order.id in active_orders) != (
            order.status in (OrderStatus.ASSIGNED, OrderStatus.IN_TRANSIT)
        ):
            add("delivery_orders", order.id, "Active state differs from assignment")
        if (order.id in attempt_orders) != (
            order.status in (OrderStatus.DELIVERED, OrderStatus.FAILED)
        ):
            add("delivery_orders", order.id, "Terminal outcome does not match state")
    return issues


def target_rows(plan: GenerationPlan) -> int:
    """Choose the configured minimum for the selected dataset."""
    return plan.standard_rows if plan.scale == DatasetScale.STANDARD else plan.load_rows


def dataset_row_count(dataset: GeneratedDataset) -> int:
    """Count operational records, excluding history and audit."""
    return sum(
        len(rows)
        for rows in (
            dataset.users,
            dataset.zones,
            dataset.service_levels,
            dataset.couriers,
            dataset.courier_zones,
            dataset.addresses,
            dataset.orders,
            dataset.parcels,
            dataset.assignments,
            dataset.attempts,
        )
    )


def enable_demo_login(dataset: GeneratedDataset, password: SecretStr) -> None:
    """Enable the documented four demo accounts using a caller-supplied password."""
    hashed = PASSWORD_HASH.hash(password.get_secret_value())
    for user in dataset.users:
        if user.email in {
            "dispatcher@example.com",
            "courier1@example.com",
            "courier2@example.com",
            "customer1@example.com",
        }:
            user.password_hash = hashed
