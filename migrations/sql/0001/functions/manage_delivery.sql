CREATE FUNCTION courier.release_assignment(
    p_order bigint,
    p_expected bigint,
    p_dispatcher bigint,
    p_replace bigint DEFAULT NULL
)
RETURNS bigint
LANGUAGE plpgsql
SECURITY DEFINER
SET search_path = pg_catalog, courier, pg_temp
AS $$
DECLARE
    target courier_assignments%ROWTYPE;
    state order_status;
BEGIN
    SELECT status
    INTO state
    FROM delivery_orders
    WHERE id = p_order
    FOR UPDATE;

    IF NOT FOUND THEN
        RAISE SQLSTATE 'CH404' USING MESSAGE = 'Order not found';
    END IF;

    IF NOT EXISTS (
        SELECT
        FROM users
        WHERE id = p_dispatcher
            AND role = 'DISPATCHER'
            AND is_active
    ) THEN
        RAISE SQLSTATE 'CH403' USING MESSAGE = 'Dispatcher access required';
    END IF;

    SELECT *
    INTO target
    FROM courier_assignments
    WHERE order_id = p_order
        AND ended_at IS NULL;

    IF state <> 'ASSIGNED'
        OR target.id IS DISTINCT FROM p_expected
        OR target.picked_up_at IS NOT NULL
        OR target.courier_id = p_replace
    THEN
        RAISE SQLSTATE 'CH409' USING MESSAGE = 'Assignment changed or pickup already confirmed';
    END IF;

    PERFORM 1
    FROM courier_profiles
    WHERE user_id IN (target.courier_id, p_replace)
    ORDER BY user_id
    FOR UPDATE;

    PERFORM 1
    FROM courier_assignments
    WHERE id = target.id
    FOR UPDATE;

    PERFORM set_config('courier.actor_id', p_dispatcher::text, true);

    UPDATE courier_assignments
    SET
        ended_at = clock_timestamp(),
        end_reason = CASE
            WHEN p_replace IS NULL THEN 'UNASSIGNED'
            ELSE 'REASSIGNED'
        END::assignment_end_reason
    WHERE id = target.id;

    UPDATE delivery_orders
    SET status = 'CREATED'
    WHERE id = p_order;

    IF p_replace IS NOT NULL THEN
        RETURN assign_courier(p_order, p_replace, p_dispatcher);
    END IF;

    RETURN target.id;
END $$;

CREATE FUNCTION courier.confirm_pickup(
    p_order bigint,
    p_courier bigint
)
RETURNS bigint
LANGUAGE plpgsql
SECURITY DEFINER
SET search_path = pg_catalog, courier, pg_temp
AS $$
DECLARE
    target courier_assignments%ROWTYPE;
    state order_status;
BEGIN
    SELECT status
    INTO state
    FROM delivery_orders
    WHERE id = p_order
    FOR UPDATE;

    IF NOT FOUND THEN
        RAISE SQLSTATE 'CH404' USING MESSAGE = 'Order not found';
    END IF;

    PERFORM 1
    FROM courier_profiles
    WHERE user_id = p_courier
    FOR UPDATE;

    SELECT *
    INTO target
    FROM courier_assignments
    WHERE order_id = p_order
        AND courier_id = p_courier
        AND ended_at IS NULL
    FOR UPDATE;

    IF NOT FOUND THEN
        RAISE SQLSTATE 'CH404' USING MESSAGE = 'Assigned order not found';
    END IF;

    IF state <> 'ASSIGNED' OR target.picked_up_at IS NOT NULL THEN
        RAISE SQLSTATE 'CH409' USING MESSAGE = 'Order cannot be picked up';
    END IF;

    PERFORM set_config('courier.actor_id', p_courier::text, true);

    UPDATE courier_assignments
    SET picked_up_at = clock_timestamp()
    WHERE id = target.id;

    UPDATE delivery_orders
    SET status = 'IN_TRANSIT'
    WHERE id = p_order;

    RETURN target.id;
END $$;

CREATE FUNCTION courier.cancel_order(
    p_order bigint,
    p_customer bigint
)
RETURNS void
LANGUAGE plpgsql
SECURITY DEFINER
SET search_path = pg_catalog, courier, pg_temp
AS $$
DECLARE
    state order_status;
    target courier_assignments%ROWTYPE;
BEGIN
    SELECT o.status
    INTO state
    FROM delivery_orders o
    JOIN addresses a ON a.id = o.pickup_address_id
    WHERE o.id = p_order
        AND a.customer_id = p_customer
    FOR UPDATE OF o;

    IF NOT FOUND THEN
        RAISE SQLSTATE 'CH404' USING MESSAGE = 'Order not found';
    END IF;

    IF state NOT IN ('CREATED', 'ASSIGNED') THEN
        RAISE SQLSTATE 'CH409' USING MESSAGE = 'Order cannot be cancelled';
    END IF;

    SELECT *
    INTO target
    FROM courier_assignments
    WHERE order_id = p_order
        AND ended_at IS NULL;

    PERFORM set_config('courier.actor_id', p_customer::text, true);

    IF target.id IS NOT NULL THEN
        PERFORM 1
        FROM courier_profiles
        WHERE user_id = target.courier_id
        FOR UPDATE;

        PERFORM 1
        FROM courier_assignments
        WHERE id = target.id
        FOR UPDATE;

        UPDATE courier_assignments
        SET
            ended_at = clock_timestamp(),
            end_reason = 'CANCELLED'
        WHERE id = target.id;
    END IF;

    UPDATE delivery_orders
    SET status = 'CANCELLED'
    WHERE id = p_order;
END $$;
