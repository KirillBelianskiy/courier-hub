-- Compare adequate samples in [start, end), retaining ties by success and punctuality.
WITH outcomes AS (
    SELECT
        a.courier_id,
        t.outcome,
        t.finished_at <= o.due_at AS on_time
    FROM
        courier.delivery_attempts t
    JOIN
        courier.courier_assignments a ON a.id = t.assignment_id
    JOIN
        courier.delivery_orders o ON o.id = t.order_id
    WHERE
        t.finished_at >= :start AND
        t.finished_at < :end
), totals AS (
    SELECT
        courier_id,
        count(*) FILTER (WHERE outcome = 'DELIVERED') AS successful,
        count(*) FILTER (WHERE outcome = 'FAILED') AS failed,
        count(*) FILTER (WHERE outcome = 'DELIVERED' AND on_time) AS on_time_successful,
        100.0 * count(*) FILTER (WHERE outcome = 'DELIVERED') / count(*) AS success_rate
    FROM
        outcomes
    GROUP BY
        courier_id
    HAVING
        count(*) >= :min_attempts
)
SELECT
    dense_rank() OVER (
        ORDER BY
            successful DESC,
            success_rate DESC,
            on_time_successful DESC
    ) AS rank,
    courier_id,
    successful,
    failed,
    on_time_successful,
    round(success_rate, 2) AS success_pct
FROM
    totals
