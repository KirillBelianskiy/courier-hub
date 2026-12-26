CREATE FUNCTION courier.refresh_zone_daily_statistics()
RETURNS timestamptz
LANGUAGE plpgsql
SECURITY DEFINER
SET search_path = pg_catalog, courier, pg_temp
AS $$
BEGIN
    IF NOT pg_try_advisory_xact_lock(146052127, 1) THEN
        RAISE SQLSTATE 'CH409' USING MESSAGE = 'Statistics refresh already in progress';
    END IF;

    REFRESH MATERIALIZED VIEW CONCURRENTLY courier.mv_zone_daily_statistics;

    RETURN clock_timestamp();
END $$;
