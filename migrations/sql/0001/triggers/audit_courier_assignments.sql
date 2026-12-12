CREATE TRIGGER audit_courier_assignments
AFTER INSERT OR UPDATE OR DELETE ON courier.courier_assignments
FOR EACH ROW EXECUTE FUNCTION courier.record_row_audit();
