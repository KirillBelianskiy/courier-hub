"""Замеры трёх запросов PostgreSQL на отдельной нагрузочной базе."""

import argparse
import asyncio
import json
from collections.abc import Iterator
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


def plan_nodes(plan: dict[str, Any]) -> Iterator[dict[str, Any]]:
    """Обходит узлы плана, включая вложенные соединения и сканирования."""
    yield plan
    for child in plan.get("Plans", []):
        yield from plan_nodes(child)


def summarize(samples: list[dict[str, Any]]) -> dict[str, Any]:
    """Сохраняет исходные планы и выбирает ближайший к медиане времени выполнения."""
    elapsed = median(sample["Execution Time"] for sample in samples)
    representative = min(samples, key=lambda sample: abs(sample["Execution Time"] - elapsed))
    plan = representative["Plan"]
    counts = {sample["Plan"]["Actual Rows"] for sample in samples}
    if len(counts) != 1 or not plan["Actual Rows"]:
        raise ValueError("Check seed, period and row counts before comparing plans")
    nodes = list(plan_nodes(plan))
    return {
        "median_ms": elapsed,
        "rows": plan["Actual Rows"],
        "hit": plan["Shared Hit Blocks"],
        "read": plan["Shared Read Blocks"],
        "indexes": sorted({node["Index Name"] for node in nodes if "Index Name" in node}),
        "nodes": [node["Node Type"] for node in nodes],
        "samples": samples,
    }


def update_document(result: dict[str, Any], path: Path) -> None:
    """Обновляет раздел документации с результатами завершённого замера."""
    start, end = "<!-- benchmark:start -->", "<!-- benchmark:end -->"
    top, _, rest = path.read_text(encoding="utf-8").partition(start)
    _, separator, bottom = rest.partition(end)
    if not separator:
        raise ValueError("Missing benchmark section in performance.md")
    period = result["period"]
    lines = [
        f"PG {result['server_version']}, {sum(result['operational_rows'].values())} строк, "
        f"{result['repeats']} повторов. Окно [{period['start']}, {period['end']}).",
        "",
        "| Запрос | Фаза | Медиана, мс | Строк | Hit / read | Узлы плана | Индексы |",
        "|---|---|---:|---:|---:|---|---|",
    ]
    for name in NAMES:
        for phase, label in (("before", "До"), ("after", "После")):
            row = result[phase][name]
            lines.append(
                f"| {name} | {label} | {row['median_ms']:.3f} | {row['rows']} | "
                f"{row['hit']} / {row['read']} | {', '.join(row['nodes'])} | "
                f"{', '.join(row['indexes']) or '—'} |"
            )
    lines.append("")
    for name, index in zip(NAMES, INDEXES, strict=True):
        before, after = result["before"][name], result["after"][name]
        change = after["median_ms"] - before["median_ms"]
        chosen = "выбран" if index in after["indexes"] else "не выбран"
        sort = (
            " Сортировка исчезла."
            if "Sort" in before["nodes"] and "Sort" not in after["nodes"]
            else ""
        )
        lines.append(
            f"- `{name}` — индекс `{index}` {chosen}, "
            f"{result['index_bytes'][index]} байт. Изменение медианы {change:+.3f} мс.{sort}"
        )
    path.write_text(
        top + start + "\n\n" + "\n".join(lines) + "\n\n" + end + bottom, encoding="utf-8"
    )


async def measure(
    conn: AsyncConnection,
    parameters: dict[str, datetime],
    repeats: int,
) -> dict[str, dict[str, Any]]:
    """Прогревает каждый запрос и собирает фактические планы и медиану времени."""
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
        reports[name] = summarize(samples)
    return reports


async def run(start: datetime, repeats: int) -> dict[str, Any]:
    """Снимает индексы эксперимента в откатываемой транзакции на нагрузочной базе."""
    settings = get_settings()
    if not settings.db_name.endswith("_load"):
        raise SystemExit("Select a dedicated database ending in _load")
    parameters = {"start": start, "end": start + timedelta(days=7)}
    engine = create_async_engine(settings.database_url(migration=True))
    try:
        async with engine.connect() as conn:
            actual = await conn.scalar(text("SELECT current_database()"))
            if actual != settings.db_name:
                raise SystemExit("Unexpected database")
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
                await conn.exec_driver_sql("SET LOCAL lock_timeout = '5s'")
                # Keep the ready-to-run schema unchanged, including on interruption.
                for index in INDEXES:
                    await conn.exec_driver_sql(f"DROP INDEX courier.{index}")
                before = await measure(conn, parameters, repeats)
                definitions = (ROOT / "migrations/sql/0003/performance_candidates.sql").read_text()
                for ddl in definitions.split(";"):
                    if ddl.strip():
                        await conn.exec_driver_sql(ddl)
                after = await measure(conn, parameters, repeats)
                for name in NAMES:
                    if before[name]["rows"] != after[name]["rows"]:
                        raise ValueError(f"{name}: result cardinality changed")
                sizes = {
                    index: await conn.scalar(
                        text("SELECT pg_relation_size(CAST(CAST(:name AS text) AS regclass))"),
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
    """Записывает фактические планы до и после добавления индексов в JSON."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--start", default="2026-11-17T00:00:00+03:00")
    parser.add_argument("--repeats", type=int, default=5)
    parser.add_argument("--output", type=Path, default=Path("docs/performance-results.json"))
    parser.add_argument("--update-docs", "--update-doc", action="store_true")
    args = parser.parse_args()
    start = datetime.fromisoformat(args.start)
    if start.tzinfo is None or args.repeats < 3:
        parser.error("Use a timezone-aware --start and at least three repeats")
    result = asyncio.run(run(start, args.repeats))
    args.output.write_text(
        json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    # if args.update_docs:
    #     update_document(result, ROOT / "docs/performance.md")
    for name in NAMES:
        before = result["before"][name]["median_ms"]
        after = result["after"][name]["median_ms"]
        print(f"{name}: {before} → {after} ms")


if __name__ == "__main__":
    main()
