CREATE FUNCTION courier.complete_delivery(
    p_order bigint,
    p_courier bigint,
    p_outcome courier.delivery_outcome,
    p_reason text
)
RETURNS bigint
LANGUAGE plpgsql
SECURITY DEFINER
SET search_path = pg_catalog, courier, pg_temp
AS $$
DECLARE
    target courier_assignments%ROWTYPE;
    state order_status;
    finished timestamptz;
    result_id bigint;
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
        IF EXISTS (
            SELECT
            FROM delivery_attempts d
            JOIN courier_assignments a ON a.id = d.assignment_id
            WHERE d.order_id = p_order
                AND a.courier_id = p_courier
        ) THEN
            RAISE SQLSTATE 'CH409' USING MESSAGE = 'Delivery already completed';
        END IF;

        RAISE SQLSTATE 'CH404' USING MESSAGE = 'Assigned order not found';
    END IF;

    IF state <> 'IN_TRANSIT' OR target.picked_up_at IS NULL THEN
        RAISE SQLSTATE 'CH409' USING MESSAGE = 'Pickup required';
    END IF;

    PERFORM set_config('courier.actor_id', p_courier::text, true);
    finished := clock_timestamp();

    INSERT INTO delivery_attempts (
        order_id,
        assignment_id,
        outcome,
        failure_reason,
        finished_at
    )
    VALUES (
        p_order,
        target.id,
        p_outcome,
        p_reason,
        finished
    )
    RETURNING id INTO result_id;

    UPDATE courier_assignments
    SET
        ended_at = finished,
        end_reason = 'FINISHED'
    WHERE id = target.id;

    UPDATE delivery_orders
    SET status = p_outcome::text::order_status
    WHERE id = p_order;

    RETURN result_id;
END $$;
