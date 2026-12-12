"""Measure three PostgreSQL query plans on a dedicated load database."""

import argparse
import asyncio
import json
from datetime import datetime, timedelta
from pathlib import Path
from statistics import median
from typing import Any

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncConnection, create_async_engine

from app.core.config import get_settings

ROOT = Path(__file__).resolve().parents[1]
NAMES = ("pending_orders", "active_assignments", "deliveries_by_period")
INDEXES = ("ix_orders_pending_due", "ix_assignments_active_time", "ix_attempts_finished_at")
OPERATIONAL_TABLES = (
    "users",
    "courier_profiles",
    "service_zones",
    "courier_zones",
    "addresses",
    "service_levels",
    "delivery_orders",
    "parcels",
    "courier_assignments",
    "delivery_attempts",
)


async def measure(
    conn: AsyncConnection,
    parameters: dict[str, datetime],
    repeats: int,
) -> dict[str, dict[str, Any]]:
    """Warm each query once, then collect actual plans and median execution time."""
    reports: dict[str, dict[str, Any]] = {}
    for name in NAMES:
        query = text((ROOT / "sql" / "explain" / f"{name}.sql").read_text())
        binds = parameters if name == "deliveries_by_period" else {}
        await conn.execute(query, binds)
        samples = []
        for _ in range(repeats):
            result = await conn.scalar(query, binds)
            sample = json.loads(result) if isinstance(result, str) else result
            samples.append(sample[0])
        reports[name] = {
            "median_ms": median(row["Execution Time"] for row in samples),
            "samples": samples,
        }
    return reports


async def run(start: datetime, repeats: int) -> dict[str, Any]:
    """Drop only candidate indexes in a reversible transaction on the load database."""
    settings = get_settings()
    if not settings.db_name.endswith("_load"):
        raise SystemExit("Select a dedicated database ending in _load")
    parameters = {"start": start, "end": start + timedelta(days=7)}
    engine = create_async_engine(settings.database_url(migration=True))
    try:
        async with engine.connect() as conn:
            row_counts: dict[str, int] = {}
            for table in OPERATIONAL_TABLES:
                await conn.exec_driver_sql(f"ANALYZE courier.{table}")
                count = await conn.scalar(text(f"SELECT count(*) FROM courier.{table}"))
                row_counts[table] = int(count)
            if sum(row_counts.values()) < 100_000:
                raise SystemExit("Load at least 100000 operational rows before benchmarking")
            await conn.commit()
            version = await conn.scalar(text("SHOW server_version"))
            await conn.rollback()
            async with conn.begin() as tx:
                # Keep the ready-to-run schema unchanged, including on interruption.
                for index in INDEXES:
                    await conn.exec_driver_sql(f"DROP INDEX IF EXISTS courier.{index}")
                before = await measure(conn, parameters, repeats)
                definitions = (ROOT / "migrations/sql/0003/performance_candidates.sql").read_text()
                for ddl in definitions.split(";"):
                    if ddl.strip():
                        await conn.exec_driver_sql(ddl)
                after = await measure(conn, parameters, repeats)
                sizes = {
                    index: await conn.scalar(
                        text("SELECT pg_relation_size(CAST(:name AS regclass))"),
                        {"name": f"courier.{index}"},
                    )
                    for index in INDEXES
                }
                await tx.rollback()
        return {
            "server_version": version,
            "operational_rows": row_counts,
            "index_bytes": sizes,
            "repeats": repeats,
            "period": {key: value.isoformat() for key, value in parameters.items()},
            "before": before,
            "after": after,
        }
    finally:
        await engine.dispose()


def main() -> None:
    """Write actual baseline and treatment plans to a JSON file."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--start", default="2026-11-17T00:00:00+03:00")
    parser.add_argument("--repeats", type=int, default=5)
    parser.add_argument("--output", type=Path, default=Path("doc/performance-results.json"))
    args = parser.parse_args()
    start = datetime.fromisoformat(args.start)
    if start.tzinfo is None or args.repeats < 1:
        parser.error("Use a timezone-aware --start and positive --repeats")
    result = asyncio.run(run(start, args.repeats))
    args.output.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n")
    for name in NAMES:
        before = result["before"][name]["median_ms"]
        after = result["after"][name]["median_ms"]
        print(f"{name}: {before} → {after} ms")


if __name__ == "__main__":
    main()
