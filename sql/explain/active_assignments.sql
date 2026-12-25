-- Dispatcher queue by assignment time; integrity indexes remain in both variants.
EXPLAIN (ANALYZE, BUFFERS, FORMAT JSON)
SELECT
    id,
    order_id,
    courier_id,
    assigned_at
FROM
    courier.courier_assignments
WHERE
    ended_at IS NULL
ORDER BY
    assigned_at,
    id
LIMIT
    25
