CREATE FUNCTION courier.protect_courier_zones()
RETURNS trigger
LANGUAGE plpgsql
SECURITY DEFINER
SET search_path = pg_catalog, courier, pg_temp
AS $$
BEGIN
    IF TG_OP = 'UPDATE' THEN
        RAISE SQLSTATE 'CH409'
            USING MESSAGE = 'Replace coverage with explicit removal and insertion';
    END IF;

    IF TG_OP = 'INSERT' THEN
        PERFORM 1
        FROM courier_profiles
        WHERE user_id = NEW.courier_id
        FOR UPDATE;

        PERFORM 1
        FROM service_zones
        WHERE id = NEW.zone_id
            AND is_active
        FOR SHARE;

        IF NOT FOUND THEN
            RAISE SQLSTATE 'CH400' USING MESSAGE = 'Zone is not active';
        END IF;

        RETURN NEW;
    END IF;

    PERFORM 1
    FROM courier_profiles
    WHERE user_id = OLD.courier_id
    FOR UPDATE;

    IF EXISTS (
        SELECT
        FROM courier_assignments a
        JOIN delivery_orders o ON o.id = a.order_id
        JOIN addresses d ON d.id IN (o.pickup_address_id, o.dropoff_address_id)
        WHERE a.courier_id = OLD.courier_id
            AND a.ended_at IS NULL
            AND d.zone_id = OLD.zone_id
    ) THEN
        RAISE SQLSTATE 'CH409' USING MESSAGE = 'Zone is required by an active assignment';
    END IF;

    RETURN OLD;
END $$;

CREATE TRIGGER protect_courier_zones
BEFORE INSERT OR UPDATE OR DELETE
ON courier.courier_zones
FOR EACH ROW
EXECUTE FUNCTION courier.protect_courier_zones();
