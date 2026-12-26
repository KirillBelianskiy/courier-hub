CREATE FUNCTION courier.record_status_change()
RETURNS trigger
LANGUAGE plpgsql
SECURITY DEFINER
SET search_path = pg_catalog, courier, pg_temp
AS $$
DECLARE
    prior order_status;
    event_at timestamptz;
BEGIN
    IF TG_OP = 'UPDATE' THEN
        IF OLD.status = NEW.status THEN
            RETURN NULL;
        END IF;

        prior := OLD.status;

        IF NEW.status IN ('ASSIGNED', 'IN_TRANSIT') THEN
            SELECT CASE
                WHEN NEW.status = 'ASSIGNED' THEN assigned_at
                ELSE picked_up_at
            END
            INTO event_at
            FROM courier_assignments
            WHERE order_id = NEW.id
                AND ended_at IS NULL;
        ELSIF NEW.status IN ('DELIVERED', 'FAILED') THEN
            SELECT finished_at
            INTO event_at
            FROM delivery_attempts
            WHERE order_id = NEW.id;
        ELSE
            SELECT max(ended_at)
            INTO event_at
            FROM courier_assignments
            WHERE order_id = NEW.id;
        END IF;
    ELSE
        event_at := NEW.created_at;
    END IF;

    INSERT INTO order_status_history (
        order_id,
        actor_id,
        previous_status,
        new_status,
        changed_at
    )
    VALUES (
        NEW.id,
        nullif(current_setting('courier.actor_id', true), '')::bigint,
        prior,
        NEW.status,
        coalesce(event_at, clock_timestamp())
    );

    RETURN NULL;
END $$;

CREATE TRIGGER record_status_change
AFTER INSERT OR UPDATE OF status
ON courier.delivery_orders
FOR EACH ROW
EXECUTE FUNCTION courier.record_status_change();
