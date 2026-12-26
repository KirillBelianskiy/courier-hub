DROP TRIGGER validate_order_deadline ON courier.delivery_orders;

DROP FUNCTION
    courier.check_deadline(),
    courier.deactivate_account(bigint),
    courier.register_account(text, text, text, courier.user_role);

REVOKE INSERT (code, name, is_active) ON courier.service_zones FROM APP_ROLE;
REVOKE INSERT (code, name, is_active, sla_minutes, max_weight_kg)
ON courier.service_levels FROM APP_ROLE;
REVOKE INSERT (customer_id, zone_id, street, building, unit, label, archived_at)
ON courier.addresses FROM APP_ROLE;
REVOKE INSERT (order_id, position, description, weight_kg) ON courier.parcels FROM APP_ROLE;
