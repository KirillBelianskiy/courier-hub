CREATE INDEX ix_orders_pending_due
ON courier.delivery_orders (
    due_at,
    id
)
WHERE status = 'CREATED';

CREATE INDEX ix_assignments_active_time
ON courier.courier_assignments (
    assigned_at,
    id
)
WHERE ended_at IS NULL;

CREATE INDEX ix_attempts_finished_at
ON courier.delivery_attempts (
    finished_at,
    id
);
