"""Run the full test suite on the dedicated Compose PostgreSQL instance."""

import os
import subprocess
import sys

from dotenv import load_dotenv
from sqlalchemy import URL


def main() -> None:
    """Build the connection URL without printing credentials or passing them as CLI args."""
    load_dotenv()
    url = URL.create(
        "postgresql+asyncpg",
        username=os.environ["POSTGRES_USER"],
        password=os.environ["POSTGRES_PASSWORD"],
        host="127.0.0.1",
        port=int(os.environ["TEST_DB_PORT"]),
        database="courier_test",
    )
    env = os.environ | {"COURIER_TEST_ADMIN_DSN": url.render_as_string(hide_password=False)}
    raise SystemExit(
        subprocess.call(
            [
                sys.executable,
                "-m",
                "pytest",
                "--cov=app",
                "--cov=scripts",
                "--cov-report=term-missing",
                *sys.argv[1:],
            ],
            env=env,
        )
    )


if __name__ == "__main__":
    main()
