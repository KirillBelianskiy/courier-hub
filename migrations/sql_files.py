"""Выполнение версионированных SQL-скриптов через соединение Alembic."""

from pathlib import Path
from typing import Protocol, cast

from alembic import context, op


class ScriptConnection(Protocol):
    """Интерфейс драйвера для выполнения SQL-скрипта без параметров."""

    async def execute(self, script: str) -> str:
        """Выполняет доверенный SQL-скрипт миграции."""
        ...


SQL_DIR = Path(__file__).resolve().parent / "sql"


def run_sql(path: str, **replacements: str) -> None:
    """Выполняет доверенный скрипт миграции через протокол asyncpg без параметров."""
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
