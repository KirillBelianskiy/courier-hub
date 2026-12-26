CREATE FUNCTION courier.validate_order_status()
RETURNS trigger
LANGUAGE plpgsql
SET search_path = pg_catalog, courier, pg_temp
AS $$
DECLARE
    current_assignment courier_assignments%ROWTYPE;
BEGIN
    IF TG_OP = 'INSERT' THEN
        IF NEW.status <> 'CREATED' THEN
            RAISE SQLSTATE 'CH409' USING MESSAGE = 'Initial order status must be CREATED';
        END IF;

        RETURN NEW;
    END IF;

    IF OLD.status = NEW.status THEN
        RETURN NEW;
    END IF;

    IF NOT (
        (OLD.status = 'CREATED' AND NEW.status IN ('ASSIGNED', 'CANCELLED'))
        OR (OLD.status = 'ASSIGNED' AND NEW.status IN ('CREATED', 'IN_TRANSIT', 'CANCELLED'))
        OR (OLD.status = 'IN_TRANSIT' AND NEW.status IN ('DELIVERED', 'FAILED'))
    ) THEN
        RAISE SQLSTATE 'CH409' USING MESSAGE = 'Invalid order status transition';
    END IF;

    SELECT *
    INTO current_assignment
    FROM courier_assignments
    WHERE order_id = NEW.id
        AND ended_at IS NULL;

    IF (NEW.status = 'ASSIGNED' AND (NOT FOUND OR current_assignment.picked_up_at IS NOT NULL))
        OR (NEW.status = 'IN_TRANSIT' AND (NOT FOUND OR current_assignment.picked_up_at IS NULL))
        OR (NEW.status NOT IN ('ASSIGNED', 'IN_TRANSIT') AND FOUND)
        OR (
            NEW.status IN ('DELIVERED', 'FAILED')
            AND NOT EXISTS (
                SELECT
                FROM delivery_attempts d
                JOIN courier_assignments a ON a.id = d.assignment_id
                WHERE d.order_id = NEW.id
                    AND d.outcome::text = NEW.status::text
                    AND a.end_reason = 'FINISHED'
                    AND a.picked_up_at <= d.finished_at
            )
        )
    THEN
        RAISE SQLSTATE 'CH409'
            USING MESSAGE = 'Order state does not match its assignment and outcome';
    END IF;

    RETURN NEW;
END $$;

CREATE TRIGGER validate_order_status
BEFORE INSERT OR UPDATE OF status
ON courier.delivery_orders
FOR EACH ROW
EXECUTE FUNCTION courier.validate_order_status();
