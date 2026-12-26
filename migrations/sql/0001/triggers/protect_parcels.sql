CREATE FUNCTION courier.protect_parcels()
RETURNS trigger
LANGUAGE plpgsql
SECURITY DEFINER
SET search_path = pg_catalog, courier, pg_temp
AS $$
DECLARE
    parent_id bigint;
    state order_status;
BEGIN
    IF TG_OP = 'UPDATE' AND NEW.order_id <> OLD.order_id THEN
        RAISE SQLSTATE 'CH409' USING MESSAGE = 'A parcel cannot be moved to another order';
    END IF;

    parent_id := CASE
        WHEN TG_OP = 'DELETE' THEN OLD.order_id
        ELSE NEW.order_id
    END;

    SELECT status
    INTO state
    FROM delivery_orders
    WHERE id = parent_id
    FOR UPDATE;

    IF NOT FOUND THEN
        RAISE SQLSTATE 'CH404' USING MESSAGE = 'Order not found';
    END IF;

    IF state <> 'CREATED'
        OR EXISTS (
            SELECT
            FROM courier_assignments
            WHERE order_id = parent_id
        )
    THEN
        RAISE SQLSTATE 'CH409' USING MESSAGE = 'Parcel composition is frozen';
    END IF;

    IF TG_OP = 'DELETE' THEN
        RETURN OLD;
    END IF;

    RETURN NEW;
END $$;

CREATE TRIGGER protect_parcels
BEFORE INSERT OR UPDATE OR DELETE
ON courier.parcels
FOR EACH ROW
EXECUTE FUNCTION courier.protect_parcels();
