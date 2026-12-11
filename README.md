# Courier Hub

Информационная система городской курьерской службы. Клиент оформляет доставку, диспетчер назначает курьера, курьер подтверждает забор и вручение либо возврат отправителю. PostgreSQL хранит историю заказов, аудит и агрегаты для отчётов. Интерфейс для работы и демонстрации — Swagger UI.

**Стек** — Python 3.12+, FastAPI, Pydantic, JWT, SQLAlchemy 2.0, asyncpg, PostgreSQL 17, Alembic, pytest и Docker Compose. Модульный монолит разделяет HTTP, прикладные операции и доступ к данным. Критические переходы выполняются в PostgreSQL.

| Каталог | Назначение |
|---|---|
| `app/` | Модели, схемы, роутеры, сервисы и репозитории десяти модулей |
| `migrations/` | Три ревизии Alembic |
| `sql/` | Схема, роли, функции, триггеры, аналитика и планы |
| `scripts/` | Загрузка данных, создание диспетчера и замеры |
| `tests/` | Тесты API и PostgreSQL, контрольные отчёты и гонки |
| `doc/` | Исходное ТЗ, архитектура, модель, матрица и сценарий защиты |

## Запуск в Docker Compose

Понадобятся Docker с Compose и свободные локальные порты 8000 и 5432. Скопируйте пример, затем заполните секреты.

```bash
cp .env.example .env
openssl rand -hex 32
```

Сгенерируйте отдельное значение для каждого параметра `POSTGRES_PASSWORD`, `DB_APP_PASSWORD`, `DB_MIGRATION_PASSWORD`, `JWT_SECRET`. Для демонстрационной базы задайте `DB_NAME=courier_hub_demo` и `DEMO_PASSWORD` длиной от восьми символов. Остальные переменные и роли описаны в `.env.example`. Порты хоста можно поменять через `HTTP_PORT` и `DB_PORT`.

```bash
docker compose up -d --build
docker compose ps -a
```

При первом старте PostgreSQL создаёт том, схему и две отдельные роли. Одноразовый сервис `migrate` применяет `alembic upgrade head`, затем запускается API. Проверка готовности API использует подключение под прикладной ролью. Повторный запуск использует существующий том. При изменении паролей существующих ролей синхронизируйте значения PostgreSQL и `.env`.

[Swagger UI](http://localhost:8000/docs) · [OpenAPI JSON](http://localhost:8000/openapi.json)

## Данные

Демонстрационный импорт работает только на пустой базе с именем, оканчивающимся на `_demo`. Нагрузочный импорт требует отдельной пустой базы с `_load`. Импорт валидирует набор и пишет его одной транзакцией, группами записей. Повторный импорт в заполненную базу отклоняется.

```bash
docker compose run --rm migrate python -m scripts.seed standard --seed 42
```

Если задан `DEMO_PASSWORD`, пароль действует для трёх аккаунтов. Остальные сгенерированные пользователи имеют только демонстрационные данные.

| Роль | Email |
|---|---|
| Клиент | `customer1@example.com` |
| Курьер | `courier1@example.com` |
| Диспетчер | `dispatcher@example.com` |

Для пустой базы без демонстрационных данных можно создать диспетчера вручную. Пароль читается из терминала.

```bash
docker compose run --rm migrate python -m scripts.create_dispatcher \
  --email dispatcher@example.com --name "Диспетчер"
```

Для нагрузочного запуска выберите другой том Compose и отдельные локальные порты. Имя базы должно оканчиваться на `_load`. Можно скопировать `.env` в игнорируемый Git файл `.env.load` и изменить `DB_NAME`, `DB_PORT` и `HTTP_PORT`.

```bash
docker compose --env-file .env.load -p courier-load up -d --build
docker compose --env-file .env.load -p courier-load run --rm migrate \
  python -m scripts.seed load --rows 100000 --seed 42
```

Порядок исследования и сохранения фактических планов описан в [документе о производительности](doc/performance.md).

## Миграции и локальная разработка

```bash
uv sync
uv run alembic history
uv run alembic upgrade head
uv run uvicorn app.main:app --reload
```

Эти команды ожидают доступный PostgreSQL и настроенную схему `courier`. Для Compose с локальным Python достаточно запустить PostgreSQL и использовать `.env` на хосте. Установить зафиксированные runtime-зависимости можно через `python -m pip install -r requirements.lock`. Dev-зависимости указаны в `pyproject.toml`.

## Проверки

```bash
uv run ruff check .
uv run ruff format --check .
uv run mypy app scripts migrations tests main.py
uv run pytest
uv run pytest --cov=app --cov=scripts --cov-report=term-missing
```

Тестам PostgreSQL нужен `COURIER_TEST_ADMIN_DSN`. Укажите строку подключения к **отдельному тестовому серверу** под ролью с правами создания баз и ролей. Каждый тест создаёт базу со случайным идентификатором и меткой `_test`, применяет настоящие миграции и удаляет только созданные им объекты. Без этой переменной pytest запускает проверки без БД и явно отмечает пропущенные проверки PostgreSQL.

## Сценарии

1. Клиент создаёт заказ с несколькими посылками. Диспетчер назначает курьера. Курьер подтверждает забор и вручение. Клиент видит результат и историю.
2. Диспетчер переназначает заказ до забора. Второй курьер возвращает посылки отправителю после неудачного вручения. Результат учитывается у второго курьера.
3. Клиент отменяет назначенный заказ до забора. Курьер освобождается, а прежнее назначение остаётся в истории.

[Сценарий защиты](doc/defense.md) · [Матрица ТЗ](doc/requirements.md) · [Итоговый отчёт](doc/scaffold_report.md)

[Архитектура](doc/architecture.md) · [ER](doc/er_diagram.md) · [Модель](doc/database.md) · [Правила](doc/business_rules.md) · [Транзакции](doc/transactions.md) · [API](doc/api.md)
