"""Generate private local Compose settings without replacing an existing configuration."""

from pathlib import Path
from secrets import token_hex


def main() -> None:
    """Write .env once with fresh, independent credentials and a dedicated volume."""
    template = Path(".env.example").read_text()
    for key in (
        "POSTGRES_PASSWORD",
        "DB_APP_PASSWORD",
        "DB_MIGRATION_PASSWORD",
        "JWT_SECRET",
        "DEMO_PASSWORD",
    ):
        template = template.replace(f"{key}=\n", f"{key}={token_hex(32)}\n")
    template = template.replace("DB_NAME=courier_hub\n", "DB_NAME=courier_hub_demo\n")
    try:
        with Path(".env").open("x") as output:
            Path(".env").chmod(0o600)
            output.write(f"COMPOSE_PROJECT_NAME=courier-demo-{token_hex(3)}\n" + template)
    except FileExistsError:
        raise SystemExit("Файл .env уже существует. Настройки сохранены без изменений.") from None


if __name__ == "__main__":
    main()
