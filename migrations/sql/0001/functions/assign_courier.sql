CREATE FUNCTION courier.assign_courier(
    p_order bigint,
    p_courier bigint,
    p_dispatcher bigint
)
RETURNS bigint
LANGUAGE plpgsql
SECURITY DEFINER
SET search_path = pg_catalog, courier, pg_temp
AS $$
DECLARE
    target delivery_orders%ROWTYPE;
    willing boolean;
    result_id bigint;
BEGIN
    SELECT *
    INTO target
    FROM delivery_orders
    WHERE id = p_order
    FOR UPDATE;

    IF NOT FOUND THEN
        RAISE SQLSTATE 'CH404' USING MESSAGE = 'Order not found';
    END IF;

    IF target.status <> 'CREATED' THEN
        RAISE SQLSTATE 'CH409' USING MESSAGE = 'Order already assigned or closed';
    END IF;

    SELECT is_available
    INTO willing
    FROM courier_profiles
    WHERE user_id = p_courier
    FOR UPDATE;

    IF NOT FOUND THEN
        RAISE SQLSTATE 'CH404' USING MESSAGE = 'Courier not found';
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

    IF NOT willing
        OR NOT EXISTS (
            SELECT
            FROM users
            WHERE id = p_courier
                AND role = 'COURIER'
                AND is_active
        )
        OR EXISTS (
            SELECT
            FROM courier_assignments
            WHERE courier_id = p_courier
                AND ended_at IS NULL
        )
    THEN
        RAISE SQLSTATE 'CH409' USING MESSAGE = 'Courier unavailable';
    END IF;

    IF EXISTS (
        SELECT
        FROM addresses d
        WHERE d.id IN (target.pickup_address_id, target.dropoff_address_id)
            AND NOT EXISTS (
                SELECT
                FROM courier_zones z
                WHERE z.courier_id = p_courier
                    AND z.zone_id = d.zone_id
            )
    ) THEN
        RAISE SQLSTATE 'CH400' USING MESSAGE = 'Courier does not cover the route';
    END IF;

    PERFORM set_config('courier.actor_id', p_dispatcher::text, true);

    INSERT INTO courier_assignments (
        order_id,
        courier_id,
        dispatcher_id,
        assigned_at
    )
    VALUES (
        p_order,
        p_courier,
        p_dispatcher,
        clock_timestamp()
    )
    RETURNING id INTO result_id;

    UPDATE delivery_orders
    SET status = 'ASSIGNED'
    WHERE id = p_order;

    RETURN result_id;
END $$;
