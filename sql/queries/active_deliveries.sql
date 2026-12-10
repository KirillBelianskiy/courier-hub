-- Current reservations and picked-up orders, with route and deadline.
SELECT v.*, v.due_at < :as_of AS is_overdue
FROM courier.v_active_deliveries v
WHERE (CAST(:zone_id AS bigint) IS NULL OR v.destination_zone_id = :zone_id)
