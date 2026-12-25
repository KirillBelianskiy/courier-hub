-- A selective time window lets PostgreSQL use the attempt timestamp index.
EXPLAIN (ANALYZE, BUFFERS, FORMAT JSON)
SELECT
    a.courier_id,
    count(*) AS completed,
    count(*) FILTER (WHERE t.outcome = 'DELIVERED') AS successful
FROM
    courier.delivery_attempts t
JOIN
    courier.courier_assignments a ON a.id = t.assignment_id
WHERE
    t.finished_at >= :start AND t.finished_at < :end
GROUP BY
    a.courier_id
