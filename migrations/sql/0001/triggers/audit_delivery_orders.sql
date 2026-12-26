CREATE FUNCTION courier.record_row_audit()
RETURNS trigger
LANGUAGE plpgsql
SECURITY DEFINER
SET search_path = pg_catalog, courier, pg_temp
AS $$
DECLARE
    before_row jsonb;
    after_row jsonb;
BEGIN
    IF TG_OP <> 'INSERT' THEN
        before_row := to_jsonb(OLD) - 'recipient_phone';
    END IF;

    IF TG_OP <> 'DELETE' THEN
        after_row := to_jsonb(NEW) - 'recipient_phone';
    END IF;

    IF before_row IS NOT DISTINCT FROM after_row THEN
        RETURN NULL;
    END IF;

    INSERT INTO audit_log (
        entity,
        entity_id,
        action,
        actor_id,
        before_state,
        after_state
    )
    VALUES (
        TG_TABLE_NAME,
        COALESCE(NEW.id, OLD.id),
        TG_OP::audit_action,
        nullif(current_setting('courier.actor_id', true), '')::bigint,
        before_row,
        after_row
    );

    RETURN NULL;
END $$;

CREATE TRIGGER audit_delivery_orders
AFTER INSERT OR UPDATE OR DELETE
ON courier.delivery_orders
FOR EACH ROW
EXECUTE FUNCTION courier.record_row_audit();
