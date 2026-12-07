"""Execute versioned PostgreSQL scripts through Alembic's connection."""

from pathlib import Path
from typing import Protocol, cast

from alembic import context, op


class ScriptConnection(Protocol):
    """Driver surface for unparameterized SQL scripts."""

    async def execute(self, script: str) -> str:
        """Execute a trusted migration script."""
        ...


SQL_DIR = Path(__file__).resolve().parents[1] / "sql"


def run_sql(path: str, **replacements: str) -> None:
    """Run a trusted migration script through asyncpg's unparameterized protocol."""
    script = (SQL_DIR / path).read_text(encoding="utf-8")
    for marker, value in replacements.items():
        script = script.replace(marker, value)
    if context.is_offline_mode():
        context.get_context().impl.static_output(script.strip())
    else:
        conn = op.get_bind().connection

        async def execute(driver: object) -> None:
            await cast(ScriptConnection, driver).execute(script)

        conn.run_async(execute)
