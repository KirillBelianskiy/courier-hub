CREATE OR REPLACE FUNCTION courier.record_status_change()
RETURNS trigger
LANGUAGE plpgsql
SECURITY DEFINER
SET search_path = pg_catalog, courier, pg_temp
AS $$
DECLARE
    prior order_status;
    event_at timestamptz;
BEGIN
    IF TG_OP = 'INSERT' THEN
        event_at := NEW.created_at;
    ELSE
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
        ELSIF prior = 'ASSIGNED' THEN
            -- Only this transition actually closed a reservation.
            SELECT ended_at
            INTO event_at
            FROM courier_assignments
            WHERE order_id = NEW.id
            ORDER BY id DESC
            LIMIT 1;
        ELSE
            -- CREATED → CANCELLED may be hours after the last release.
            event_at := clock_timestamp();
        END IF;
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
        event_at
    );

    RETURN NULL;
END $$;
