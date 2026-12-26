-- The migration replaces APP_ROLE with a safely quoted configured identifier.
GRANT USAGE ON SCHEMA courier TO APP_ROLE;

GRANT SELECT ON
    courier.users,
    courier.courier_profiles,
    courier.courier_zones,
    courier.addresses,
    courier.service_zones,
    courier.service_levels,
    courier.delivery_orders,
    courier.parcels,
    courier.order_status_history,
    courier.courier_assignments,
    courier.delivery_attempts,
    courier.v_active_deliveries,
    courier.v_courier_performance,
    courier.mv_zone_daily_statistics
TO APP_ROLE;

GRANT INSERT (email, full_name, password_hash, role) ON courier.users TO APP_ROLE;
GRANT UPDATE (full_name, is_active) ON courier.users TO APP_ROLE;

GRANT INSERT ON
    courier.courier_profiles,
    courier.service_zones,
    courier.service_levels,
    courier.courier_zones,
    courier.addresses,
    courier.parcels
TO APP_ROLE;

GRANT INSERT (
    pickup_address_id,
    dropoff_address_id,
    service_level_id,
    recipient_name,
    recipient_phone,
    created_at,
    due_at
)
ON courier.delivery_orders TO APP_ROLE;

GRANT UPDATE (is_available) ON courier.courier_profiles TO APP_ROLE;
GRANT UPDATE (name, is_active) ON courier.service_zones TO APP_ROLE;
GRANT UPDATE (name, is_active, max_weight_kg, sla_minutes) ON courier.service_levels TO APP_ROLE;
GRANT UPDATE (service_level_id, due_at) ON courier.delivery_orders TO APP_ROLE;
GRANT DELETE ON courier.courier_zones, courier.parcels TO APP_ROLE;

GRANT USAGE ON SEQUENCE
    courier.users_id_seq,
    courier.service_zones_id_seq,
    courier.service_levels_id_seq,
    courier.addresses_id_seq,
    courier.delivery_orders_id_seq,
    courier.parcels_id_seq
TO APP_ROLE;

REVOKE EXECUTE ON ALL FUNCTIONS IN SCHEMA courier FROM PUBLIC;

GRANT EXECUTE ON FUNCTION
    courier.assign_courier(bigint, bigint, bigint),
    courier.release_assignment(bigint, bigint, bigint, bigint),
    courier.complete_delivery(bigint, bigint, courier.delivery_outcome, text),
    courier.confirm_pickup(bigint, bigint),
    courier.cancel_order(bigint, bigint),
    courier.validate_order_composition(bigint),
    courier.refresh_zone_daily_statistics()
TO APP_ROLE;
