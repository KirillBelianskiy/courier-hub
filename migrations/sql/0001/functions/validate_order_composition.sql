CREATE FUNCTION courier.validate_order_composition(p_order bigint)
RETURNS void
LANGUAGE plpgsql
SET search_path = pg_catalog, courier, pg_temp
AS $$
DECLARE
    total numeric;
    maximum numeric;
BEGIN
    SELECT
        s.max_weight_kg,
        (
            SELECT sum(p.weight_kg)
            FROM parcels p
            WHERE p.order_id = o.id
        )
    INTO maximum, total
    FROM delivery_orders o
    JOIN service_levels s ON s.id = o.service_level_id
    WHERE o.id = p_order;

    IF NOT FOUND THEN
        RAISE SQLSTATE 'CH404' USING MESSAGE = 'Order not found';
    END IF;

    IF total IS NULL OR total > maximum THEN
        RAISE SQLSTATE 'CH400' USING MESSAGE = 'Parcel composition violates the service level';
    END IF;
END $$;
