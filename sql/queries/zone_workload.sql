-- Current order backlog and free courier capacity by destination zone.
WITH work AS (
    SELECT
        d.zone_id,
        count(*) FILTER (WHERE o.status = 'CREATED') AS waiting_orders,
        count(*) FILTER (WHERE o.status = 'ASSIGNED') AS assigned_orders,
        count(*) FILTER (WHERE o.status = 'IN_TRANSIT') AS in_transit_orders,
        count(*) AS open_orders,
        count(*) FILTER (WHERE o.due_at < :as_of) AS overdue_orders
    FROM
        courier.delivery_orders o
    JOIN
        courier.addresses d ON d.id = o.dropoff_address_id
    WHERE
        o.status IN ('CREATED', 'ASSIGNED', 'IN_TRANSIT')
    GROUP BY
        d.zone_id
), capacity AS (
    SELECT
        z.zone_id,
        count(*) AS available_couriers
    FROM
        courier.courier_zones z
    JOIN
        courier.courier_profiles c ON c.user_id = z.courier_id AND
                                      c.is_available
    JOIN
        courier.users u ON u.id = c.user_id AND
                           u.is_active
    WHERE
        NOT EXISTS (
            SELECT FROM
                       courier.courier_assignments a
                   WHERE
                       a.courier_id = c.user_id AND
                       a.ended_at IS NULL
    )
    GROUP BY
        z.zone_id
)
SELECT
    z.id AS zone_id,
    coalesce(w.waiting_orders, 0) AS waiting_orders,
    coalesce(w.assigned_orders, 0) AS assigned_orders,
    coalesce(w.in_transit_orders, 0) AS in_transit_orders,
    coalesce(w.open_orders, 0) AS open_orders,
    coalesce(w.overdue_orders, 0) AS overdue_orders,
    coalesce(c.available_couriers, 0) AS available_couriers
FROM
    courier.service_zones z
LEFT JOIN
    work w ON w.zone_id = z.id
LEFT JOIN
    capacity c ON c.zone_id = z.id
WHERE
    (
        CAST(:zone_id AS bigint) IS NULL OR
        z.id = :zone_id
    )
