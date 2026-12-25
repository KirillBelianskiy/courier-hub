-- Live, all-time performance directly from the ordinary view.
SELECT
    courier_id,
    successful,
    failed,
    coalesce(round(100.0 * successful / nullif(total, 0), 2), 0) AS success_pct
FROM
    courier.v_courier_performance
