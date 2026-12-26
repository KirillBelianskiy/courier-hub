-- Successful handovers in [start, end); a handover at the deadline counts as on time.
SELECT
    d.zone_id AS destination_zone_id,
    o.service_level_id,
    count(*) AS delivered,
    count(*) FILTER (WHERE t.finished_at <= o.due_at) AS on_time,
    round(
        100.0 * count(*) FILTER (WHERE t.finished_at <= o.due_at) / count(*),
        2
    ) AS on_time_pct
FROM courier.delivery_attempts t
JOIN courier.delivery_orders o ON o.id = t.order_id
JOIN courier.addresses d ON d.id = o.dropoff_address_id
WHERE t.outcome = 'DELIVERED'
    AND t.finished_at >= :start
    AND t.finished_at < :end
GROUP BY d.zone_id, o.service_level_id
