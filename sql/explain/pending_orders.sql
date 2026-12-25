-- Representative dispatch queue under deadline ordering.
EXPLAIN (ANALYZE, BUFFERS, FORMAT JSON)
SELECT
    o.id,
    o.due_at
FROM
    courier.delivery_orders o
WHERE
    o.status = 'CREATED' AND
    NOT EXISTS (
        SELECT FROM
                   courier.courier_assignments a
               WHERE
                   a.order_id = o.id AND
                   a.ended_at IS NULL
    )
ORDER BY
    o.due_at,
    o.id
LIMIT
    25
