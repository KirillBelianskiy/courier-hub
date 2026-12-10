# Итоговый отчёт по каркасу Courier Hub

Каркас создан для команды из трёх человек на основе исходного ТЗ преподавателя в папке `doc/`. Основные артефакты — [модель данных и связи](database.md), [ER-диаграмма](er_diagram.md), [API](api.md), [матрица ТЗ](requirements.md) и [план работы](implementation_plan.md).

## Архитектурные решения

- Модульный монолит. Роутеры описывают HTTP, сервисы владеют границами транзакций, репозитории получают одну асинхронную сессию на команду. Табличные ограничения объявлены SQLAlchemy.
- Десять предметных и две журнальные таблицы. Связь учётной записи и профиля курьера — 1 к 0..1, покрытие зон — M:N, посылки и назначения — связь с заказом 1:M.
- Владелец заказа определяется через адрес забора. Адреса версионируются архивацией и вставкой новой записи. Состав заказа фиксируется после первого назначения, включая случаи снятия назначения.
- Два частичных UNIQUE-индекса защищают активные резервы. На один заказ допускается один конечный результат, привязанный к фактически отработавшему назначению. Неудачная доставка завершается после возврата посылок.
- Swagger содержит JWT Bearer, роли и схемы ввода, вывода и ошибок. На этом этапе бизнес-операции возвращают 501.

## Сервисы и репозитории

| Модуль | Сервис | Репозиторий |
|---|---|---|
| auth | `AuthService` | `UserRepository` |
| users | `UserService` | `UserRepository` |
| couriers | `CourierService` | `CourierRepository` |
| zones | `ZoneService` | `ZoneRepository` |
| addresses | `AddressService` | `AddressRepository` |
| service_levels | `ServiceLevelService` | `ServiceLevelRepository` |
| orders | `OrderService` | `OrderRepository` |
| assignments | `AssignmentService` | `AssignmentRepository` |
| deliveries | `DeliveryService` | `DeliveryRepository` |
| analytics | `AnalyticsService` | `AnalyticsRepository` |

## PostgreSQL

| Объект | Контракты |
|---|---|
| Функции | `assign_courier`, `complete_delivery`, `validate_order_composition`, `refresh_zone_daily_statistics`. |
| Триггеры | `validate_order_status`, `protect_parcels`, `protect_order_identity`, `protect_address_revision`, `validate_order_composition_header`, `validate_order_composition_parcels`, `record_status_change`, `audit_delivery_orders`, `audit_courier_assignments`. |
| Представления | `v_active_deliveries`, `v_courier_performance`, `mv_zone_daily_statistics`. |
| Аналитика | Восемь SQL-контрактов. Рейтинг и дневная динамика спроектированы как многоэтапные отчёты. |
| Миграции | `0001_initial_schema → 0002_address_archiving`. Вторая ревизия предусматривает изменение существующей схемы с сохранением адресов. |

[Перечень всех 12 таблиц, связей и функциональных зависимостей](database.md)

## Технические проверки

| Проверка | Результат |
|---|---|
| Python 3.12, импорты и синтаксис | `compileall` и импорт модулей прошли. |
| Стиль и типы | Ruff check, Ruff format --check и строгий mypy прошли. |
| SQLAlchemy | 12 мапперов сконфигурированы. PostgreSQL-диалект скомпилировал 12 CREATE TABLE, 5 CREATE TYPE и индексы. |
| FastAPI | 53 операции на 41 пути, уникальные operationId, роли, JWT, контракты ошибок. HTTP 200 для Swagger и OpenAPI, HTTP 501 для бизнес-заглушек. |
| Alembic | История содержит две ревизии, одна вершина. |
| Pytest | Найдено 34 сценария. Все 34 помечены `skip` с причиной TODO. |
| Docker Compose | `docker compose config --quiet` прошёл. Проверены два сервиса, том, healthchecks и передача параметров. |
| Исполнение на PostgreSQL | Docker daemon был остановлен. Локальный PostgreSQL не запустился из-за ограничения общей памяти. Миграции, SQL-контракты и интеграционные тесты ждут реализации и запуска на сервере. |
| Границы реализации | Структурной проверкой подтверждены типизированные заглушки в сервисах, репозиториях, роутерах, миграциях и тестах. SQL бизнес-операций и отчётов состоит из комментариев. Исполняемый SQL ограничен технической настройкой ролей и схемы. |

## Дальнейшая реализация

1. Ревизии, ограничения, SQL-функции и права.
2. Аккаунты и JWT/RBAC, справочники и адресная книга.
3. Заказы, выдача, доставка и отмена. Затем проверки отката и конкурентных назначений.
4. Генераторы, пакетная загрузка, аналитика, представления, контрольные тесты и реальные замеры.
5. Сквозная демонстрация, индивидуальные записки и оформление вклада участников.

[Распределение задач между тремя участниками](implementation_plan.md#распределение)

## Дерево проекта

```text
courier-hub/
├── app/
│   ├── common/
│   │   ├── __init__.py
│   │   ├── enums.py
│   │   ├── pagination.py
│   │   └── schemas.py
│   ├── core/
│   │   ├── __init__.py
│   │   ├── config.py
│   │   ├── dependencies.py
│   │   ├── exceptions.py
│   │   ├── http.py
│   │   └── security.py
│   ├── db/
│   │   ├── __init__.py
│   │   ├── audit.py
│   │   ├── base.py
│   │   ├── models.py
│   │   └── session.py
│   ├── modules/
│   │   ├── addresses/
│   │   │   ├── __init__.py
│   │   │   ├── models.py
│   │   │   ├── repository.py
│   │   │   ├── router.py
│   │   │   ├── schemas.py
│   │   │   └── service.py
│   │   ├── analytics/
│   │   │   ├── __init__.py
│   │   │   ├── repository.py
│   │   │   ├── router.py
│   │   │   ├── schemas.py
│   │   │   └── service.py
│   │   ├── assignments/
│   │   │   ├── __init__.py
│   │   │   ├── models.py
│   │   │   ├── repository.py
│   │   │   ├── router.py
│   │   │   ├── schemas.py
│   │   │   └── service.py
│   │   ├── auth/
│   │   │   ├── __init__.py
│   │   │   ├── router.py
│   │   │   ├── schemas.py
│   │   │   └── service.py
│   │   ├── couriers/
│   │   │   ├── __init__.py
│   │   │   ├── models.py
│   │   │   ├── repository.py
│   │   │   ├── router.py
│   │   │   ├── schemas.py
│   │   │   └── service.py
│   │   ├── deliveries/
│   │   │   ├── __init__.py
│   │   │   ├── models.py
│   │   │   ├── repository.py
│   │   │   ├── router.py
│   │   │   ├── schemas.py
│   │   │   └── service.py
│   │   ├── orders/
│   │   │   ├── __init__.py
│   │   │   ├── models.py
│   │   │   ├── repository.py
│   │   │   ├── router.py
│   │   │   ├── schemas.py
│   │   │   └── service.py
│   │   ├── service_levels/
│   │   │   ├── __init__.py
│   │   │   ├── models.py
│   │   │   ├── repository.py
│   │   │   ├── router.py
│   │   │   ├── schemas.py
│   │   │   └── service.py
│   │   ├── users/
│   │   │   ├── __init__.py
│   │   │   ├── models.py
│   │   │   ├── repository.py
│   │   │   ├── router.py
│   │   │   ├── schemas.py
│   │   │   └── service.py
│   │   ├── zones/
│   │   │   ├── __init__.py
│   │   │   ├── models.py
│   │   │   ├── repository.py
│   │   │   ├── router.py
│   │   │   ├── schemas.py
│   │   │   └── service.py
│   │   ├── __init__.py
│   │   └── dependencies.py
│   ├── __init__.py
│   └── main.py
├── doc/
│   ├── api.md
│   ├── architecture.md
│   ├── business_rules.md
│   ├── database.md
│   ├── er_diagram.md
│   ├── implementation_plan.md
│   ├── performance.md
│   ├── requirements.md
│   ├── scaffold_report.md
│   ├── transactions.md
│   └── Техническое_задание_итоговый_курсовой_проект.pdf
├── migrations/
│   ├── versions/
│   │   ├── 0001_initial_schema.py
│   │   └── 0002_address_archiving.py
│   ├── env.py
│   └── script.py.mako
├── scripts/
│   ├── __init__.py
│   ├── bulk_load.py
│   ├── generate_data.py
│   └── seed.py
├── sql/
│   ├── explain/
│   │   ├── active_assignments.sql
│   │   ├── deliveries_by_period.sql
│   │   └── pending_orders.sql
│   ├── functions/
│   │   ├── assign_courier.sql
│   │   ├── complete_delivery.sql
│   │   ├── refresh_zone_daily_statistics.sql
│   │   └── validate_order_composition.sql
│   ├── indexes/
│   │   └── performance_candidates.sql
│   ├── queries/
│   │   ├── active_deliveries.sql
│   │   ├── average_delivery_time.sql
│   │   ├── courier_performance.sql
│   │   ├── courier_ranking.sql
│   │   ├── daily_delivery_dynamics.sql
│   │   ├── on_time_delivery_statistics.sql
│   │   ├── pending_orders.sql
│   │   └── zone_workload.sql
│   ├── roles/
│   │   ├── application_grants.sql
│   │   └── bootstrap.sql
│   ├── triggers/
│   │   ├── audit_courier_assignments.sql
│   │   ├── audit_delivery_orders.sql
│   │   ├── protect_address_revision.sql
│   │   ├── protect_order_identity.sql
│   │   ├── protect_parcels.sql
│   │   ├── record_status_change.sql
│   │   ├── validate_order_composition.sql
│   │   └── validate_order_status.sql
│   └── views/
│       ├── mv_zone_daily_statistics.sql
│       ├── v_active_deliveries.sql
│       └── v_courier_performance.sql
├── tests/
│   ├── analytics/
│   │   └── test_reports.py
│   ├── concurrency/
│   │   └── test_assignment_transactions.py
│   ├── integration/
│   │   ├── test_catalog_and_addresses.py
│   │   ├── test_constraints_and_audit.py
│   │   └── test_order_lifecycle.py
│   ├── unit/
│   │   ├── test_access.py
│   │   └── test_order_rules.py
│   └── conftest.py
├── .dockerignore
├── .env.example
├── .gitignore
├── .python-version
├── alembic.ini
├── docker-compose.yml
├── Dockerfile
├── main.py
├── pyproject.toml
├── README.md
└── requirements.lock
```
