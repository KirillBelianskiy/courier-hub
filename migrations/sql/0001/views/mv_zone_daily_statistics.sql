CREATE MATERIALIZED VIEW courier.mv_zone_daily_statistics AS
SELECT
    (t.finished_at AT TIME ZONE CITY_TIMEZONE)::date AS day,
    d.zone_id AS destination_zone_id,
    o.service_level_id,
    count(*) FILTER (WHERE t.outcome = 'DELIVERED') AS successful,
    count(*) FILTER (WHERE t.outcome = 'FAILED') AS failed,
    count(*) FILTER (WHERE t.outcome = 'DELIVERED' AND t.finished_at <= o.due_at) AS on_time
FROM courier.delivery_attempts t
JOIN courier.delivery_orders o ON o.id = t.order_id
JOIN courier.addresses d ON d.id = o.dropoff_address_id
GROUP BY 1, 2, 3;

CREATE UNIQUE INDEX uq_mv_zone_daily_statistics
ON courier.mv_zone_daily_statistics (
    day,
    destination_zone_id,
    service_level_id
);
