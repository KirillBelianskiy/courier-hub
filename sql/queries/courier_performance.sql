-- Terminal outcomes in [start, end), attributed to the performing courier.
WITH totals AS (
    SELECT
        a.courier_id,
        count(*) FILTER (WHERE t.outcome = 'DELIVERED') AS successful,
        count(*) FILTER (WHERE t.outcome = 'FAILED') AS failed
    FROM
        courier.delivery_attempts t
    JOIN
        courier.courier_assignments a ON a.id = t.assignment_id
    WHERE
        t.finished_at >= :start AND
        t.finished_at < :end
    GROUP BY
        a.courier_id
)
SELECT
    c.user_id AS courier_id,
    coalesce(t.successful, 0) AS successful,
    coalesce(t.failed, 0) AS failed,
    coalesce(round(100.0 * t.successful / nullif(t.successful + t.failed, 0), 2), 0) AS success_pct
FROM
    courier.courier_profiles c
LEFT JOIN
    totals t ON t.courier_id = c.user_id
