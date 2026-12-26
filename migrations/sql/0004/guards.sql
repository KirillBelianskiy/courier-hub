-- Only an owner can provision a dispatcher. The API may create customers and couriers.
CREATE FUNCTION courier.register_account(
    p_email text,
    p_name text,
    p_hash text,
    p_role courier.user_role
)
RETURNS bigint
LANGUAGE plpgsql
SECURITY DEFINER
SET search_path = pg_catalog, courier, pg_temp
AS $$
DECLARE
    account_id bigint;
BEGIN
    IF p_role IS NULL OR p_role NOT IN ('CUSTOMER', 'COURIER') THEN
        RAISE SQLSTATE 'CH403' USING MESSAGE = 'Administrative provisioning required';
    END IF;

    INSERT INTO users (
        email,
        full_name,
        password_hash,
        role
    )
    VALUES (
        p_email,
        p_name,
        p_hash,
        p_role
    )
    RETURNING id INTO account_id;

    RETURN account_id;
END $$;

CREATE FUNCTION courier.deactivate_account(p_user bigint)
RETURNS void
LANGUAGE plpgsql
SECURITY DEFINER
SET search_path = pg_catalog, courier, pg_temp
AS $$
DECLARE
    account_role user_role;
BEGIN
    -- Serialize with dispatch before locking the account.
    PERFORM 1
    FROM courier_profiles
    WHERE user_id = p_user
    FOR UPDATE;

    SELECT role
    INTO account_role
    FROM users
    WHERE id = p_user
    FOR UPDATE;

    IF NOT FOUND THEN
        RAISE SQLSTATE 'CH404' USING MESSAGE = 'Account not found';
    END IF;

    IF account_role = 'DISPATCHER'
        OR EXISTS (
            SELECT
            FROM courier_assignments
            WHERE courier_id = p_user
                AND ended_at IS NULL
        )
    THEN
        RAISE SQLSTATE 'CH409' USING MESSAGE = 'Protected or occupied account';
    END IF;

    UPDATE users
    SET is_active = false
    WHERE id = p_user;
END $$;

CREATE FUNCTION courier.check_deadline()
RETURNS trigger
LANGUAGE plpgsql
SET search_path = pg_catalog, courier, pg_temp
AS $$
DECLARE
    minutes integer;
BEGIN
    SELECT sla_minutes
    INTO minutes
    FROM service_levels
    WHERE id = NEW.service_level_id
    FOR SHARE;

    IF NEW.due_at IS DISTINCT FROM NEW.created_at + make_interval(mins => minutes) THEN
        RAISE SQLSTATE 'CH400' USING MESSAGE = 'Deadline does not match service terms';
    END IF;

    RETURN NEW;
END $$;

-- Runs after protect_order_identity has locked the route and service level.
CREATE TRIGGER validate_order_deadline
BEFORE INSERT OR UPDATE OF service_level_id, due_at
ON courier.delivery_orders
FOR EACH ROW
EXECUTE FUNCTION courier.check_deadline();

REVOKE INSERT (email, full_name, password_hash, role), UPDATE (is_active)
ON courier.users FROM APP_ROLE;

REVOKE INSERT ON
    courier.service_zones,
    courier.service_levels,
    courier.addresses,
    courier.parcels
FROM APP_ROLE;

GRANT INSERT (code, name, is_active) ON courier.service_zones TO APP_ROLE;
GRANT INSERT (code, name, is_active, sla_minutes, max_weight_kg)
ON courier.service_levels TO APP_ROLE;
GRANT INSERT (customer_id, zone_id, street, building, unit, label, archived_at)
ON courier.addresses TO APP_ROLE;
GRANT INSERT (order_id, position, description, weight_kg) ON courier.parcels TO APP_ROLE;

-- Identity defaults do not require direct sequence access.
REVOKE USAGE ON SEQUENCE
    courier.users_id_seq,
    courier.service_zones_id_seq,
    courier.service_levels_id_seq,
    courier.addresses_id_seq,
    courier.delivery_orders_id_seq,
    courier.parcels_id_seq
FROM APP_ROLE;

REVOKE EXECUTE ON ALL FUNCTIONS IN SCHEMA courier FROM PUBLIC;

GRANT EXECUTE ON FUNCTION
    courier.register_account(text, text, text, courier.user_role),
    courier.deactivate_account(bigint)
TO APP_ROLE;
