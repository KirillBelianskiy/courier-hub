-- CREATED orders awaiting a courier, with elapsed minutes and parcel totals.
SELECT
    o.*,
    p.customer_id, o.due_at < :as_of AS is_overdue,
    greatest(0, extract(epoch FROM (:as_of - o.created_at)) / 60) AS waiting_minutes,
    totals.parcel_count, totals.total_weight_kg
FROM
    courier.delivery_orders o
JOIN
    courier.addresses p ON p.id = o.pickup_address_id
JOIN
    courier.addresses d ON d.id = o.dropoff_address_id
CROSS JOIN LATERAL (
    SELECT
        count(*) AS parcel_count,
        sum(weight_kg) AS total_weight_kg
    FROM
        courier.parcels
    WHERE
        order_id = o.id
) totals
WHERE
    o.status = 'CREATED' AND
    (
        CAST(:zone_id AS bigint) IS NULL OR
        d.zone_id = :zone_id
    ) AND
    NOT EXISTS (
      SELECT FROM
                 courier.courier_assignments a
             WHERE
                 a.order_id = o.id AND
                 a.ended_at IS NULL
  )
