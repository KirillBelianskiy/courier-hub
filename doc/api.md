# HTTP API

Swagger доступен по `/docs`, исходная схема — по `/openapi.json`. Для защищённых операций используется `Authorization: Bearer <access_token>`. Разрешённые роли указаны в поле `x-roles`. Идентификаторы в пути — положительные bigint. Служебный ответ каркаса на доменный вызов — 501 с `detail.code=not_implemented`.

Коллекции возвращают `items`, `total`, `limit` и `offset`. Общие параметры коллекций — `limit` от 1 до 100, `offset` от 0 и `direction` (asc/desc). Значения `sort` определены перечислениями конкретных схем. К сортировке добавляется стабильный вторичный ключ. Отчётные строки вычисляются на всём отфильтрованном наборе до пагинации. Статус `204` возвращает пустое тело.

Колонка «Ошибки» указывает предвидимые ответы операции. Ответы 500/501 описаны для всех операций. При наличии параметров или тела Swagger также описывает стандартный 422 FastAPI. Ошибки приложения используют `ErrorResponse` с полями `detail.code` и `detail.message`. Соответствие SQLSTATE приведено в [документации транзакций](transactions.md#ошибки).

## Регистрация и вход

Публичная регистрация создаёт клиента. Вход возвращает токен для активной учётной записи.

| Операция | Доступ | Ввод | Успех | Ошибки |
|---|---|---|---|---|
| `POST /auth/register` | Открыто | `CustomerRegistration` | 201 `UserRead` | 409, 503 |
| `POST /auth/login` | Открыто | `LoginRequest` | 200 `AccessToken` | 401, 503 |

## Аккаунты

Каждый пользователь управляет своим отображаемым именем через /users/me. Диспетчер просматривает аккаунты и деактивирует клиентов и свободных курьеров.

| Операция | Доступ | Ввод | Успех | Ошибки |
|---|---|---|---|---|
| `GET /users/me` | Все три роли | — | 200 `UserRead` | 401, 503 |
| `PUT /users/me` | Все три роли | `UserUpdate` | 200 `UserRead` | 401, 503 |
| `GET /users` | Диспетчер | Пагинация, `role`, `is_active`, `sort` | 200 `Page<UserRead>` | 401, 403, 503 |
| `GET /users/{id}` | Диспетчер | — | 200 `UserRead` | 401, 403, 404, 503 |
| `POST /users/{id}/deactivate` | Диспетчер | — | 200 `UserRead` | 401, 403, 404, 409, 503 |

## Курьеры

Для нового назначения курьер должен быть активным, доступным, свободным и покрывать обе зоны. Наличие предложенного кандидата в списке не резервирует его.

| Операция | Доступ | Ввод | Успех | Ошибки |
|---|---|---|---|---|
| `POST /couriers` | Диспетчер | `CourierCreate` | 201 `CourierRead` | 400, 401, 403, 404, 409, 503 |
| `GET /couriers` | Диспетчер | Пагинация, `zone_id`, `is_available`, `is_active`, `sort` | 200 `Page<CourierRead>` | 401, 403, 503 |
| `GET /couriers/available` | Диспетчер | Пагинация, `order_id`, `sort` | 200 `Page<CourierRead>` | 401, 403, 404, 503 |
| `GET /couriers/{id}` | Диспетчер | — | 200 `CourierRead` | 401, 403, 404, 503 |
| `PUT /couriers/{id}` | Диспетчер | `CourierUpdate` | 200 `CourierRead` | 401, 403, 404, 503 |
| `PUT /couriers/{id}/availability` | Диспетчер | `AvailabilityUpdate` | 200 `CourierRead` | 401, 403, 404, 503 |
| `PUT /couriers/{id}/zones/{zone_id}` | Диспетчер | — | 200 `CourierRead` | 400, 401, 403, 404, 503 |
| `DELETE /couriers/{id}/zones/{zone_id}` | Диспетчер | — | 204 | 401, 403, 404, 409, 503 |

## Зоны

Клиент видит доступные районы. Диспетчер видит также отключённые районы, меняет имя и доступность.

| Операция | Доступ | Ввод | Успех | Ошибки |
|---|---|---|---|---|
| `POST /zones` | Диспетчер | `ZoneCreate` | 201 `ZoneRead` | 401, 403, 409, 503 |
| `GET /zones` | Клиент, Диспетчер | Пагинация, `is_active`, `sort` | 200 `Page<ZoneRead>` | 401, 403, 503 |
| `GET /zones/{id}` | Клиент, Диспетчер | — | 200 `ZoneRead` | 401, 403, 404, 503 |
| `PUT /zones/{id}` | Диспетчер | `ZoneUpdate` | 200 `ZoneRead` | 401, 403, 404, 503 |

## Адресная книга

Клиент видит только свои адреса. Замена возвращает новую запись с новым ID, DELETE архивирует старую. Параметр include_archived добавляет исторические версии.

| Операция | Доступ | Ввод | Успех | Ошибки |
|---|---|---|---|---|
| `POST /addresses` | Клиент | `AddressCreate` | 201 `AddressRead` | 400, 401, 403, 404, 503 |
| `GET /addresses` | Клиент | Пагинация, `zone_id`, `include_archived`, `sort` | 200 `Page<AddressRead>` | 401, 403, 503 |
| `GET /addresses/{id}` | Клиент | — | 200 `AddressRead` | 401, 403, 404, 503 |
| `DELETE /addresses/{id}` | Клиент | — | 204 | 401, 403, 404, 503 |
| `POST /addresses/{id}/replace` | Клиент | `AddressUpdate` | 201 `AddressRead` | 400, 401, 403, 404, 409, 503 |

## Типы доставки

Клиент выбирает активный тип. Диспетчер видит каталог целиком. Изменение SLA или лимита использованного типа даёт 409.

| Операция | Доступ | Ввод | Успех | Ошибки |
|---|---|---|---|---|
| `POST /service-levels` | Диспетчер | `ServiceLevelCreate` | 201 `ServiceLevelRead` | 401, 403, 409, 503 |
| `GET /service-levels` | Клиент, Диспетчер | Пагинация, `is_active`, `sort` | 200 `Page<ServiceLevelRead>` | 401, 403, 503 |
| `GET /service-levels/{id}` | Клиент, Диспетчер | — | 200 `ServiceLevelRead` | 401, 403, 404, 503 |
| `PUT /service-levels/{id}` | Диспетчер | `ServiceLevelUpdate` | 200 `ServiceLevelRead` | 401, 403, 404, 409, 503 |

## Заказы

Клиент видит свои заказы, курьер — открытые назначения и собственные завершённые доставки. Диспетчер видит все заказы. Скрытый заказ даёт 404.

| Операция | Доступ | Ввод | Успех | Ошибки |
|---|---|---|---|---|
| `POST /orders` | Клиент | `OrderCreate` | 201 `OrderRead` | 400, 401, 403, 404, 409, 503 |
| `GET /orders` | Все три роли | Пагинация, `status`, `destination_zone_id`, `service_level_id`, `sort` | 200 `Page<OrderSummary>` | 401, 503 |
| `GET /orders/{id}` | Все три роли | — | 200 `OrderRead` | 401, 404, 503 |
| `PUT /orders/{id}` | Клиент | `OrderUpdate` | 200 `OrderRead` | 400, 401, 403, 404, 409, 503 |
| `POST /orders/{id}/cancel` | Клиент | — | 200 `OrderSummary` | 401, 403, 404, 409, 503 |
| `GET /orders/{id}/history` | Все три роли | Пагинация | 200 `Page<OrderStatusRead>` | 401, 404, 503 |

## Ручные назначения

Снятие и переназначение требуют expected_assignment_id, чтобы устаревшая команда не затронула новое назначение.

| Операция | Доступ | Ввод | Успех | Ошибки |
|---|---|---|---|---|
| `POST /dispatch/orders/{id}/assign` | Диспетчер | `AssignCourier` | 201 `AssignmentRead` | 400, 401, 403, 404, 409, 503 |
| `POST /dispatch/orders/{id}/unassign` | Диспетчер | `UnassignCourier` | 200 `AssignmentRead` | 401, 403, 404, 409, 503 |
| `POST /dispatch/orders/{id}/reassign` | Диспетчер | `ReassignCourier` | 201 `AssignmentRead` | 400, 401, 403, 404, 409, 503 |
| `GET /dispatch/orders/{id}/assignment` | Диспетчер | — | 200 `AssignmentRead` | 401, 403, 404, 503 |
| `GET /dispatch/orders/{id}/assignments` | Диспетчер | Пагинация, `active_only`, `sort` | 200 `Page<AssignmentRead>` | 401, 403, 404, 503 |

## Работа курьера

Забор и результат привязаны к собственному активному назначению. При fail курьер указывает причину и подтверждает возврат всех посылок.

| Операция | Доступ | Ввод | Успех | Ошибки |
|---|---|---|---|---|
| `GET /deliveries/assignments` | Курьер | Пагинация, `active_only`, `sort` | 200 `Page<AssignmentRead>` | 401, 403, 503 |
| `GET /deliveries/history` | Курьер | Пагинация, `outcome`, `sort` | 200 `Page<DeliveryAttemptRead>` | 401, 403, 503 |
| `POST /deliveries/{order_id}/pickup` | Курьер | — | 200 `AssignmentRead` | 401, 403, 404, 409, 503 |
| `POST /deliveries/{order_id}/complete` | Курьер | — | 201 `DeliveryAttemptRead` | 401, 403, 404, 409, 503 |
| `POST /deliveries/{order_id}/fail` | Курьер | `DeliveryFailure` | 201 `DeliveryAttemptRead` | 400, 401, 403, 404, 409, 503 |

## Аналитика

Отчётный период задаётся полуинтервалом [date_from, date_to) в часовом поясе города. Параметр as_of сравнивает сроки с указанным временем для текущих статусов. Если он опущен, берётся текущее время. 404 у оперативного отчёта означает неизвестную зону. Дневная динамика использует снимок на момент последнего обновления материализованного представления.

| Операция | Доступ | Ввод | Успех | Ошибки |
|---|---|---|---|---|
| `GET /analytics/active-deliveries` | Диспетчер | Пагинация, `destination_zone_id`, `as_of`, `sort` | 200 `Page<ActiveDeliveryRow>` | 401, 403, 404, 503 |
| `GET /analytics/pending-orders` | Диспетчер | Пагинация, `destination_zone_id`, `as_of`, `sort` | 200 `Page<PendingOrderRow>` | 401, 403, 404, 503 |
| `GET /analytics/courier-performance` | Диспетчер | Пагинация, `date_from`, `date_to`, `sort` | 200 `Page<CourierPerformanceRow>` | 400, 401, 403, 503 |
| `GET /analytics/on-time` | Диспетчер | Пагинация, `date_from`, `date_to`, `sort` | 200 `Page<OnTimeDeliveryRow>` | 400, 401, 403, 503 |
| `GET /analytics/average-delivery-time` | Диспетчер | Пагинация, `date_from`, `date_to`, `sort` | 200 `Page<AverageDeliveryTimeRow>` | 400, 401, 403, 503 |
| `GET /analytics/courier-ranking` | Диспетчер | Пагинация, `date_from`, `date_to`, `sort`, `min_attempts` | 200 `Page<CourierRankingRow>` | 400, 401, 403, 503 |
| `GET /analytics/daily-dynamics` | Диспетчер | Пагинация, `date_from`, `date_to`, `sort` | 200 `Page<DailyDeliveryRow>` | 400, 401, 403, 503 |
| `GET /analytics/zone-workload` | Диспетчер | Пагинация, `destination_zone_id`, `as_of`, `sort` | 200 `Page<ZoneWorkloadRow>` | 401, 403, 404, 503 |
| `POST /analytics/views/refresh` | Диспетчер | — | 200 `RefreshResult` | 401, 403, 409, 503 |
