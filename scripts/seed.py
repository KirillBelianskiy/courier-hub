"""Generate and load standard or performance data into a dedicated database."""

import argparse
import asyncio
import sys
from datetime import datetime

from pydantic import SecretStr
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from app.core.config import get_settings
from scripts.bulk_load import DataLoadError, LoadResult, bulk_load_data
from scripts.generate_data import (
    DatasetScale,
    GenerationPlan,
    enable_demo_login,
    generate_dataset,
    validate_generated_data,
)


async def seed_database(
    session: AsyncSession,
    plan: GenerationPlan,
    *,
    batch_size: int = 1_000,
    demo_password: SecretStr | None = None,
) -> LoadResult:
    """Validate the generated dataset before starting its atomic import."""
    dataset = generate_dataset(plan)
    issues = validate_generated_data(dataset, plan)
    if issues:
        raise DataLoadError(f"{len(issues)} validation issues; first: {issues[0]}")
    if demo_password is not None and demo_password.get_secret_value():
        if not 8 <= len(demo_password.get_secret_value()) <= 128:
            raise DataLoadError("DEMO_PASSWORD must contain 8 to 128 characters")
        enable_demo_login(dataset, demo_password)
    return await bulk_load_data(session, dataset, batch_size=batch_size)


async def run(plan: GenerationPlan, batch_size: int) -> LoadResult:
    """Run the import using the migration role, isolated from the application pool."""
    settings = get_settings()
    suffix = "_demo" if plan.scale == DatasetScale.STANDARD else "_load"
    if not settings.db_name.endswith(suffix):
        raise DataLoadError(f"Choose an empty database ending in {suffix}")
    engine = create_async_engine(settings.database_url(migration=True))
    try:
        async with async_sessionmaker(engine)() as session:
            return await seed_database(
                session,
                plan,
                batch_size=batch_size,
                demo_password=settings.demo_password
                if plan.scale == DatasetScale.STANDARD
                else None,
            )
    finally:
        await engine.dispose()


def main() -> None:
    """Read seed configuration and report committed record and batch counts."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("scale", choices=tuple(DatasetScale))
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--rows", type=int)
    parser.add_argument("--batch-size", type=int, default=1_000)
    parser.add_argument("--reference-at", default="2026-12-01T12:00:00+03:00")
    args = parser.parse_args()
    sizes = {}
    if args.rows is not None:
        sizes["standard_rows" if args.scale == DatasetScale.STANDARD else "load_rows"] = args.rows
    try:
        plan = GenerationPlan(
            scale=DatasetScale(args.scale),
            seed=args.seed,
            reference_at=datetime.fromisoformat(args.reference_at),
            **sizes,
        )
        result = asyncio.run(run(plan, args.batch_size))
    except (DataLoadError, ValueError, RuntimeError) as exc:
        sys.exit(str(exc))
    print(
        f"Loaded {result.operational_rows} operational rows in {result.batch_count} insert batches"
    )


if __name__ == "__main__":
    main()
