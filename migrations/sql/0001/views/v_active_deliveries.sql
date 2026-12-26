CREATE VIEW courier.v_active_deliveries AS
SELECT
    o.*,
    p.customer_id,
    d.zone_id AS destination_zone_id,
    a.id AS assignment_id,
    a.courier_id,
    a.picked_up_at,
    concat_ws(', ', p.street, p.building, p.unit) AS pickup_location,
    concat_ws(', ', d.street, d.building, d.unit) AS dropoff_location
FROM courier.delivery_orders o
JOIN courier.courier_assignments a ON a.order_id = o.id
    AND a.ended_at IS NULL
JOIN courier.addresses p ON p.id = o.pickup_address_id
JOIN courier.addresses d ON d.id = o.dropoff_address_id
WHERE o.status IN ('ASSIGNED', 'IN_TRANSIT');
