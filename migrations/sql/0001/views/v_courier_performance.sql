CREATE VIEW courier.v_courier_performance AS
SELECT
    c.user_id AS courier_id,
    count(d.id) FILTER (WHERE d.outcome = 'DELIVERED') AS successful,
    count(d.id) FILTER (WHERE d.outcome = 'FAILED') AS failed,
    count(d.id) AS total
FROM courier.courier_profiles c
LEFT JOIN courier.courier_assignments a ON a.courier_id = c.user_id
LEFT JOIN courier.delivery_attempts d ON d.assignment_id = a.id
GROUP BY c.user_id;
