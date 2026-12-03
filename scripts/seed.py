"""Declare the reproducible database seed entry point."""

from sqlalchemy.ext.asyncio import AsyncSession

from scripts.bulk_load import LoadResult
from scripts.generate_data import GenerationPlan


async def seed_database(
    session: AsyncSession, plan: GenerationPlan, *, batch_size: int = 1_000
) -> LoadResult:
    """Generate, validate and import the requested dataset into a dedicated database."""
    raise NotImplementedError
