CREATE FUNCTION courier.protect_address_revision()
RETURNS trigger
LANGUAGE plpgsql
SET search_path = pg_catalog, courier, pg_temp
AS $$
BEGIN
    IF (to_jsonb(OLD) - 'archived_at') <> (to_jsonb(NEW) - 'archived_at')
        OR (OLD.archived_at IS NOT NULL AND OLD.archived_at IS DISTINCT FROM NEW.archived_at)
    THEN
        RAISE SQLSTATE 'CH409' USING MESSAGE = 'Address revision is immutable';
    END IF;

    RETURN NEW;
END $$;

CREATE TRIGGER protect_address_revision
BEFORE UPDATE
ON courier.addresses
FOR EACH ROW
EXECUTE FUNCTION courier.protect_address_revision();
