"""Подготовка локальных настроек Compose с сохранением существующего файла."""

from os import open as open_file
from pathlib import Path
from secrets import token_hex


def main() -> None:
    """Создаёт .env с отдельными секретами и именем демонстрационного проекта Compose."""
    template = Path(".env.example").read_text(encoding="utf-8")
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
        with open(".env", "x", encoding="utf-8", opener=private_file) as output:
            output.write(f"COMPOSE_PROJECT_NAME=courier-demo-{token_hex(3)}\n" + template)
    except FileExistsError:
        raise SystemExit("Файл .env уже существует. Настройки сохранены без изменений.") from None


def private_file(path: str, flags: int) -> int:
    """На Unix создаёт файл с правами только для владельца."""
    return open_file(path, flags, 0o600)


if __name__ == "__main__":
    main()
