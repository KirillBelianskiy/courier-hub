-- Daily outcomes from the materialized snapshot in [date_from, date_to), including empty days.
WITH totals AS (
    SELECT
        day,
        sum(successful)::bigint AS successful,
        sum(failed)::bigint AS failed
    FROM
        courier.mv_zone_daily_statistics
    WHERE
        day >= :date_from AND
        day < :date_to
    GROUP BY
        day
), calendar AS (
    SELECT
        CAST(:date_from AS date) + n AS day
    FROM
        generate_series(0, CAST(:date_to AS date) - CAST(:date_from AS date) - 1) AS g(n)
), dense_days AS (
    SELECT
        c.day,
        coalesce(t.successful, 0) AS successful,
        coalesce(t.failed, 0) AS failed,
        coalesce(t.successful, 0) + coalesce(t.failed, 0) AS total
    FROM
        calendar c
    LEFT JOIN
        totals t USING (day)
)
SELECT
    d.*,
    total - lag(total) OVER (
        ORDER BY day
    ) AS change_from_previous_day,
    CAST(sum(total) OVER (
        ORDER BY day
    ) AS bigint) AS running_total
FROM
    dense_days d
