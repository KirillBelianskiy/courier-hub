CREATE FUNCTION courier.check_order_composition_deferred()
RETURNS trigger
LANGUAGE plpgsql
SET search_path = pg_catalog, courier, pg_temp
AS $$
BEGIN
    IF TG_TABLE_NAME = 'delivery_orders' THEN
        PERFORM validate_order_composition(NEW.id);
    ELSIF TG_OP = 'DELETE' THEN
        PERFORM validate_order_composition(OLD.order_id);
    ELSE
        PERFORM validate_order_composition(NEW.order_id);
    END IF;

    RETURN NULL;
END $$;

CREATE CONSTRAINT TRIGGER validate_order_composition_header
AFTER INSERT OR UPDATE OF service_level_id
ON courier.delivery_orders
DEFERRABLE INITIALLY DEFERRED
FOR EACH ROW
EXECUTE FUNCTION courier.check_order_composition_deferred();

CREATE CONSTRAINT TRIGGER validate_order_composition_parcels
AFTER INSERT OR UPDATE OR DELETE
ON courier.parcels
DEFERRABLE INITIALLY DEFERRED
FOR EACH ROW
EXECUTE FUNCTION courier.check_order_composition_deferred();
