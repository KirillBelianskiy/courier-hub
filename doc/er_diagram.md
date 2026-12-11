# ER-диаграмма

```mermaid
erDiagram
    USERS ||--o| COURIER_PROFILES : "профиль"
    USERS ||--o{ ADDRESSES : "владеет"
    USERS ||--o{ COURIER_ASSIGNMENTS : "назначает"
    USERS |o--o{ ORDER_STATUS_HISTORY : "актор"
    USERS |o--o{ AUDIT_LOG : "актор"
    COURIER_PROFILES ||--o{ COURIER_ZONES : "обслуживает"
    SERVICE_ZONES ||--o{ COURIER_ZONES : "зона курьера"
    SERVICE_ZONES ||--o{ ADDRESSES : "район адреса"
    ADDRESSES ||--o{ DELIVERY_ORDERS : "отправление"
    ADDRESSES ||--o{ DELIVERY_ORDERS : "получение"
    SERVICE_LEVELS ||--o{ DELIVERY_ORDERS : "условия"
    DELIVERY_ORDERS ||--|{ PARCELS : "содержит"
    DELIVERY_ORDERS ||--o{ COURIER_ASSIGNMENTS : "история"
    COURIER_PROFILES ||--o{ COURIER_ASSIGNMENTS : "исполнитель"
    DELIVERY_ORDERS ||--o| DELIVERY_ATTEMPTS : "результат"
    COURIER_ASSIGNMENTS ||--o| DELIVERY_ATTEMPTS : "фактическое исполнение"
    DELIVERY_ORDERS ||--o{ ORDER_STATUS_HISTORY : "статусы"

    USERS {
        bigint id PK
        string email UK
        enum role
        boolean is_active
    }
    COURIER_PROFILES {
        bigint user_id PK, FK
        boolean is_available
    }
    SERVICE_ZONES {
        bigint id PK
        string code UK
        boolean is_active
    }
    COURIER_ZONES {
        bigint courier_id PK, FK
        bigint zone_id PK, FK
    }
    ADDRESSES {
        bigint id PK
        bigint customer_id FK
        bigint zone_id FK
        string street
        string building
        timestamptz archived_at
    }
    SERVICE_LEVELS {
        bigint id PK
        string code UK
        numeric max_weight_kg
        int sla_minutes
    }
    DELIVERY_ORDERS {
        bigint id PK
        bigint pickup_address_id FK
        bigint dropoff_address_id FK
        bigint service_level_id FK
        string recipient_name
        string recipient_phone
        enum status
        timestamptz due_at
    }
    PARCELS {
        bigint id PK
        bigint order_id FK
        int position
        numeric weight_kg
    }
    COURIER_ASSIGNMENTS {
        bigint id PK
        bigint order_id FK
        bigint courier_id FK
        bigint dispatcher_id FK
        timestamptz picked_up_at
        timestamptz ended_at
    }
    DELIVERY_ATTEMPTS {
        bigint id PK
        bigint order_id FK, UK
        bigint assignment_id FK, UK
        enum outcome
        timestamptz finished_at
    }
    ORDER_STATUS_HISTORY {
        bigint id PK
        bigint order_id FK
        bigint actor_id FK
        enum new_status
        timestamptz changed_at
    }
    AUDIT_LOG {
        bigint id PK
        bigint actor_id FK
        string entity
        bigint entity_id
        enum action
        jsonb before_state
        jsonb after_state
    }
```

Кардинальность посылок показывает состояние после коммита. Тип и ID сущности в журнале аудита сохраняются без FK на сам объект. Кардинальность текущего назначения ограничивают частичные индексы поверх исторической связи 1:M.
