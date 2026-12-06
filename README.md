# Courier Hub

Каркас курсового проекта по базам данных «Разработка информационной системы управления заказами курьерской службы на основе PostgreSQL». Клиент оформляет доставку, диспетчер вручную назначает курьера, курьер отмечает забор посылок и результат. Система рассчитана на работу в одном городе. Интерфейс проекта — REST API со Swagger.

В каркасе объявлены модели, API, SQL-контракты, миграции и тестовые сценарии. Бизнес-операции сейчас возвращают HTTP 501, а тестовые сценарии отмечены `skip`. Реализация курсовой начинается с [плана работы](doc/implementation_plan.md).

## Запуск Swagger локально

Понадобится Python 3.12+. Для просмотра Swagger можно запустить FastAPI без PostgreSQL и `.env`.

```bash
uv sync
uv run uvicorn app.main:app --reload
```

При установке через pip вместо uv можно использовать Python 3.12 и `python -m pip install -r requirements.lock`. Инструменты разработки перечислены в группе `dev` в `pyproject.toml`.

[Swagger](http://localhost:8000/docs) · [OpenAPI JSON](http://localhost:8000/openapi.json)

## Запуск в Docker Compose

1. Выполните `cp .env.example .env`.
2. Заполните `POSTGRES_PASSWORD`, `DB_APP_PASSWORD`, `DB_MIGRATION_PASSWORD` и `JWT_SECRET` отдельными значениями. Для каждого можно выполнить `openssl rand -hex 32`. Имена ролей должны различаться.
3. Запустите Compose.

```bash
docker compose config --quiet
docker compose up --build --wait
```

Compose поднимает два сервиса. PostgreSQL хранит данные в томе `postgres_data`. При первом старте он создаёт прикладную и миграционную роли и схему `courier`. Вместе с приложением миграции не запускаются. Для будущего применения миграций с хоста предусмотрена роль `DB_MIGRATION_USER`. Если меняете параметры подключения после создания тома, роли и пароли нужно менять в самой базе.

## Проверка каркаса

```bash
uv run ruff check .
uv run ruff format --check .
uv run mypy app scripts migrations tests main.py
uv run alembic heads
uv run pytest --collect-only -q
uv run pytest -q
```

До реализации миграций используйте `alembic history` и `alembic heads` для просмотра графа ревизий. Для запуска на хосте из `.env` используются `DB_HOST=localhost` и опубликованный `DB_PORT`.

## Документация

| Файл | Содержание |
|---|---|
| [Архитектура](doc/architecture.md) | Слои, состав модулей, три сквозных сценария и границы MVP |
| [Модель данных](doc/database.md) и [ER-диаграмма](doc/er_diagram.md) | 12 таблиц, кардинальности, функциональные зависимости и ограничения |
| [Бизнес-правила](doc/business_rules.md) | Переходы, инварианты, источник каждой проверки |
| [Транзакции](doc/transactions.md) | Блокировки, гонки, откат и преобразование ошибок PostgreSQL |
| [API](doc/api.md) | Операции, схемы, доступ, успешные ответы и ошибки |
| [Производительность](doc/performance.md) | Три эксперимента и шаблон сравнения |
| [Матрица ТЗ](doc/requirements.md) | Соответствие оригинальному заданию преподавателя |
| [План реализации](doc/implementation_plan.md) | Последовательность задач, контрольные данные и работа троих участников |
| [Итоговый отчёт](doc/scaffold_report.md) | Полное дерево и технические проверки |
