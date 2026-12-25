-- Mean order-to-handover minutes, by service level, for [start, end).
SELECT
    o.service_level_id, count(*) AS delivered,
    round(avg(extract(epoch FROM (t.finished_at - o.created_at)) / 60), 2) AS average_minutes
FROM
    courier.delivery_attempts t
JOIN
    courier.delivery_orders o ON o.id = t.order_id
WHERE
    t.outcome = 'DELIVERED' AND
    t.finished_at >= :start AND
    t.finished_at < :end
GROUP BY
    o.service_level_id
