# HTTP API

Swagger доступен по `/docs`, OpenAPI — по `/openapi.json`. Защищённые операции принимают `Authorization: Bearer <access_token>`. Поле `x-roles` описывает разрешённые роли, а сервис проверяет принадлежность ресурса. Идентификаторы в пути — положительные bigint. Логическое значение в JSON вместо ID или длительности тарифа даёт 422. Подтверждение возврата принимает только JSON `true`. Число `1` и строка `"true"` дают 422.

Коллекции возвращают `items`, `total`, `limit`, `offset`. Общие параметры — `limit` от 1 до 100, `offset` от 0 и `direction` (asc/desc). Вторичный ключ делает порядок стабильным. В аналитике ранги и окна вычисляются до применения пагинации.

Таблица перечисляет успешные и ожидаемые ответы. FastAPI возвращает 422 при неверном формате. Ответы 400–409, 500 и 503 используют `detail.code` и `detail.message`. Таблица преобразования SQLSTATE находится в [описании транзакций](transactions.md#ошибки).


## Регистрация и вход

Публичная регистрация создаёт клиента. Вход возвращает токен для активной учётной записи.

| Маршрут | Доступ | Ввод | Ответ | Ошибки |
|---|---|---|---|---|
| `POST /auth/register` | Публичный | `CustomerRegistration` | 201 `UserRead` | 409, 503 |
| `POST /auth/login` | Публичный | `LoginRequest` | 200 `AccessToken` | 401, 503 |

## Пользователи

Текущая учётная запись доступна по /users/me. Диспетчер управляет активностью клиентов и свободных курьеров.

| Маршрут | Доступ | Ввод | Ответ | Ошибки |
|---|---|---|---|---|
| `GET /users/me` | Клиент, Курьер, Диспетчер | — | 200 `UserRead` | 401, 503 |
| `PUT /users/me` | Клиент, Курьер, Диспетчер | `UserUpdate` | 200 `UserRead` | 401, 503 |
| `GET /users` | Диспетчер | Пагинация, `role`, `is_active`, `sort` | 200 `Page<UserRead>` | 401, 403, 503 |
| `GET /users/{id}` | Диспетчер | — | 200 `UserRead` | 401, 403, 404, 503 |
| `POST /users/{id}/deactivate` | Диспетчер | — | 200 `UserRead` | 401, 403, 404, 409, 503 |

## Курьеры

Диспетчер управляет профилями, готовностью к назначениям и районами. Список доступных курьеров показывает кандидатов на момент чтения.

| Маршрут | Доступ | Ввод | Ответ | Ошибки |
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

Диспетчер видит весь справочник. Клиент видит активные районы.

| Маршрут | Доступ | Ввод | Ответ | Ошибки |
|---|---|---|---|---|
| `POST /zones` | Диспетчер | `ZoneCreate` | 201 `ZoneRead` | 401, 403, 409, 503 |
| `GET /zones` | Клиент, Диспетчер | Пагинация, `is_active`, `sort` | 200 `Page<ZoneRead>` | 401, 403, 503 |
| `GET /zones/{id}` | Клиент, Диспетчер | — | 200 `ZoneRead` | 401, 403, 404, 503 |
| `PUT /zones/{id}` | Диспетчер | `ZoneUpdate` | 200 `ZoneRead` | 401, 403, 404, 503 |

## Адреса

Клиент управляет своей адресной книгой. DELETE архивирует версию, а replace создаёт запись с новым ID.

| Маршрут | Доступ | Ввод | Ответ | Ошибки |
|---|---|---|---|---|
| `POST /addresses` | Клиент | `AddressCreate` | 201 `AddressRead` | 400, 401, 403, 404, 503 |
| `GET /addresses` | Клиент | Пагинация, `zone_id`, `include_archived`, `sort` | 200 `Page<AddressRead>` | 401, 403, 503 |
| `GET /addresses/{id}` | Клиент | — | 200 `AddressRead` | 401, 403, 404, 503 |
| `DELETE /addresses/{id}` | Клиент | — | 204 | 401, 403, 404, 503 |
| `POST /addresses/{id}/replace` | Клиент | `AddressUpdate` | 201 `AddressRead` | 400, 401, 403, 404, 409, 503 |

## Типы доставки

Клиент видит активные типы. Смена лимита и SLA уже использованного типа возвращает 409.

| Маршрут | Доступ | Ввод | Ответ | Ошибки |
|---|---|---|---|---|
| `POST /service-levels` | Диспетчер | `ServiceLevelCreate` | 201 `ServiceLevelRead` | 401, 403, 409, 503 |
| `GET /service-levels` | Клиент, Диспетчер | Пагинация, `is_active`, `sort` | 200 `Page<ServiceLevelRead>` | 401, 403, 503 |
| `GET /service-levels/{id}` | Клиент, Диспетчер | — | 200 `ServiceLevelRead` | 401, 403, 404, 503 |
| `PUT /service-levels/{id}` | Диспетчер | `ServiceLevelUpdate` | 200 `ServiceLevelRead` | 401, 403, 404, 409, 503 |

## Заказы

Клиент видит принадлежащие ему заказы, курьер видит текущие назначения и свои завершённые доставки, диспетчер видит все заказы.

| Маршрут | Доступ | Ввод | Ответ | Ошибки |
|---|---|---|---|---|
| `POST /orders` | Клиент | `OrderCreate` | 201 `OrderRead` | 400, 401, 403, 404, 409, 503 |
| `GET /orders` | Клиент, Курьер, Диспетчер | Пагинация, `status`, `destination_zone_id`, `service_level_id`, `sort` | 200 `Page<OrderSummary>` | 401, 503 |
| `GET /orders/{id}` | Клиент, Курьер, Диспетчер | — | 200 `OrderRead` | 401, 404, 503 |
| `PUT /orders/{id}` | Клиент | `OrderUpdate` | 200 `OrderRead` | 400, 401, 403, 404, 409, 503 |
| `POST /orders/{id}/cancel` | Клиент | — | 200 `OrderSummary` | 401, 403, 404, 409, 503 |
| `GET /orders/{id}/history` | Клиент, Курьер, Диспетчер | Пагинация | 200 `Page<OrderStatusRead>` | 401, 404, 503 |
| `GET /orders/{id}/result` | Клиент, Курьер, Диспетчер | — | 200 `DeliveryAttemptRead` | 401, 404, 503 |

## Назначения

Снятие и переназначение требуют expected_assignment_id. Устаревший ID даёт 409.

| Маршрут | Доступ | Ввод | Ответ | Ошибки |
|---|---|---|---|---|
| `POST /dispatch/orders/{id}/assign` | Диспетчер | `AssignCourier` | 201 `AssignmentRead` | 400, 401, 403, 404, 409, 503 |
| `POST /dispatch/orders/{id}/unassign` | Диспетчер | `UnassignCourier` | 200 `AssignmentRead` | 401, 403, 404, 409, 503 |
| `POST /dispatch/orders/{id}/reassign` | Диспетчер | `ReassignCourier` | 201 `AssignmentRead` | 400, 401, 403, 404, 409, 503 |
| `GET /dispatch/orders/{id}/assignment` | Диспетчер | — | 200 `AssignmentRead` | 401, 403, 404, 503 |
| `GET /dispatch/orders/{id}/assignments` | Диспетчер | Пагинация, `active_only`, `sort` | 200 `Page<AssignmentRead>` | 401, 403, 404, 503 |

## Доставки

Курьер может изменять только своё активное назначение. Неудачная доставка завершается после явного подтверждения возврата.

| Маршрут | Доступ | Ввод | Ответ | Ошибки |
|---|---|---|---|---|
| `GET /deliveries/assignments` | Курьер | Пагинация, `active_only`, `sort` | 200 `Page<AssignmentRead>` | 401, 403, 503 |
| `GET /deliveries/history` | Курьер | Пагинация, `outcome`, `sort` | 200 `Page<DeliveryAttemptRead>` | 401, 403, 503 |
| `POST /deliveries/{order_id}/pickup` | Курьер | — | 200 `AssignmentRead` | 401, 403, 404, 409, 503 |
| `POST /deliveries/{order_id}/complete` | Курьер | — | 201 `DeliveryAttemptRead` | 401, 403, 404, 409, 503 |
| `POST /deliveries/{order_id}/fail` | Курьер | `DeliveryFailure` | 201 `DeliveryAttemptRead` | 400, 401, 403, 404, 409, 503 |

## Аналитика

Окно отчёта включает date_from и исключает date_to. В активных доставках и нагрузке зон `as_of` задаёт момент сравнения с дедлайном. В очереди он также определяет минуты ожидания, с нижней границей ноль. Значение с часовым поясом по умолчанию равно текущему времени. При равенстве дедлайну просрочки нет. Статусы, состав очередей и доступность курьеров всегда текущие, исторический снимок не строится. Дневная динамика читает снимок последнего обновления.

| Маршрут | Доступ | Ввод | Ответ | Ошибки |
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
| `GET /analytics/courier-performance/lifetime` | Диспетчер | Пагинация | 200 `Page<CourierPerformanceRow>` | 401, 403, 503 |
