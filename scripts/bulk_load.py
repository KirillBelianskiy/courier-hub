"""Declare the batch loader and its error and reporting contracts."""

from dataclasses import dataclass

from sqlalchemy.ext.asyncio import AsyncSession

from scripts.generate_data import GeneratedDataset


@dataclass(frozen=True, slots=True)
class LoadResult:
    """Summarize committed rows and processed batches."""

    operational_rows: int
    batch_count: int


class DataLoadError(Exception):
    """Report the failing phase or batch after rolling back the import."""


async def bulk_load_data(
    session: AsyncSession, dataset: GeneratedDataset, *, batch_size: int = 1_000
) -> LoadResult:
    """Load validated batches using an import transaction and preserve lifecycle invariants."""
    raise NotImplementedError
