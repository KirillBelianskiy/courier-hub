-- Technical first-run provisioning. The official image invokes this only for a new volume.
-- psql quotes both identifiers and password literals. No application tables are created here.
\set ON_ERROR_STOP on
\getenv db_name POSTGRES_DB
\getenv app_role DB_APP_USER
\getenv app_password DB_APP_PASSWORD
\getenv migration_role DB_MIGRATION_USER
\getenv migration_password DB_MIGRATION_PASSWORD

BEGIN;

CREATE ROLE
    :"app_role"
LOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE NOREPLICATION
PASSWORD :'app_password';

CREATE ROLE
    :"migration_role"
LOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE NOREPLICATION
PASSWORD :'migration_password';


REVOKE
    ALL
ON DATABASE
    :"db_name"
FROM
    PUBLIC;

GRANT
    CONNECT
ON DATABASE
    :"db_name"
TO
    :"app_role",
    :"migration_role";

GRANT
    TEMPORARY
ON DATABASE
    :"db_name"
TO
    :"migration_role";

REVOKE
    ALL
ON SCHEMA
    public
FROM
    PUBLIC;


CREATE SCHEMA
    courier
AUTHORIZATION
    :"migration_role";

GRANT
    USAGE
ON SCHEMA
    courier
TO
    :"app_role";

ALTER ROLE
    :"app_role"
IN DATABASE
    :"db_name"
SET
    search_path
TO
    courier;

ALTER ROLE
    :"migration_role"
IN DATABASE
    :"db_name"
SET
    search_path
TO
    pg_catalog;

ALTER DEFAULT PRIVILEGES FOR ROLE
    :"migration_role"
REVOKE EXECUTE ON
    FUNCTIONS
FROM
    PUBLIC;

COMMIT;
