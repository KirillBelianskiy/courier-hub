CREATE FUNCTION courier.protect_service_terms()
RETURNS trigger
LANGUAGE plpgsql
SET search_path = pg_catalog, courier, pg_temp
AS $$
BEGIN
    IF (NEW.max_weight_kg, NEW.sla_minutes) IS DISTINCT FROM (OLD.max_weight_kg, OLD.sla_minutes)
        AND EXISTS (
            SELECT
            FROM delivery_orders
            WHERE service_level_id = OLD.id
        )
    THEN
        RAISE SQLSTATE 'CH409' USING MESSAGE = 'Published terms are used by existing orders';
    END IF;

    RETURN NEW;
END $$;

CREATE TRIGGER protect_service_terms
BEFORE UPDATE
ON courier.service_levels
FOR EACH ROW
EXECUTE FUNCTION courier.protect_service_terms();
