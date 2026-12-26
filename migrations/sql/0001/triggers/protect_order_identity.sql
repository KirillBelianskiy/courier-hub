CREATE FUNCTION courier.protect_order_identity()
RETURNS trigger
LANGUAGE plpgsql
SET search_path = pg_catalog, courier, pg_temp
AS $$
BEGIN
    IF TG_OP = 'INSERT' THEN
        PERFORM 1
        FROM addresses
        WHERE id IN (NEW.pickup_address_id, NEW.dropoff_address_id)
        ORDER BY id
        FOR SHARE;

        PERFORM 1
        FROM service_zones
        WHERE id IN (
            SELECT zone_id
            FROM addresses
            WHERE id IN (NEW.pickup_address_id, NEW.dropoff_address_id)
        )
        ORDER BY id
        FOR SHARE;

        IF NOT EXISTS (
            SELECT
            FROM addresses a
            JOIN addresses b ON b.customer_id = a.customer_id
            JOIN users u ON u.id = a.customer_id
                AND u.role = 'CUSTOMER'
            JOIN service_zones z1 ON z1.id = a.zone_id
                AND z1.is_active
            JOIN service_zones z2 ON z2.id = b.zone_id
                AND z2.is_active
            WHERE a.id = NEW.pickup_address_id
                AND b.id = NEW.dropoff_address_id
                AND to_jsonb(a) ->> 'archived_at' IS NULL
                AND to_jsonb(b) ->> 'archived_at' IS NULL
        ) THEN
            RAISE SQLSTATE 'CH400' USING MESSAGE = 'Invalid order route';
        END IF;
    ELSE
        IF (
            NEW.pickup_address_id,
            NEW.dropoff_address_id,
            NEW.created_at,
            NEW.recipient_name,
            NEW.recipient_phone
        ) IS DISTINCT FROM (
            OLD.pickup_address_id,
            OLD.dropoff_address_id,
            OLD.created_at,
            OLD.recipient_name,
            OLD.recipient_phone
        ) THEN
            RAISE SQLSTATE 'CH409' USING MESSAGE = 'Order route and recipient are immutable';
        END IF;

        IF (NEW.service_level_id, NEW.due_at) IS DISTINCT FROM (OLD.service_level_id, OLD.due_at)
            AND (
                OLD.status <> 'CREATED'
                OR EXISTS (
                    SELECT
                    FROM courier_assignments
                    WHERE order_id = OLD.id
                )
            )
        THEN
            RAISE SQLSTATE 'CH409' USING MESSAGE = 'Order service terms are frozen';
        END IF;
    END IF;

    IF TG_OP = 'INSERT' OR NEW.service_level_id <> OLD.service_level_id THEN
        PERFORM 1
        FROM service_levels
        WHERE id = NEW.service_level_id
            AND is_active
        FOR SHARE;

        IF NOT FOUND THEN
            RAISE SQLSTATE 'CH400' USING MESSAGE = 'Service level is inactive';
        END IF;
    END IF;

    RETURN NEW;
END $$;

CREATE TRIGGER protect_order_identity
BEFORE INSERT OR UPDATE
ON courier.delivery_orders
FOR EACH ROW
EXECUTE FUNCTION courier.protect_order_identity();
