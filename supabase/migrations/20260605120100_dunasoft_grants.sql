-- Expose dunasoft schema to Supabase API (local dev)
GRANT USAGE ON SCHEMA dunasoft TO anon, authenticated, service_role;

GRANT SELECT ON ALL TABLES IN SCHEMA dunasoft TO anon, authenticated, service_role;

ALTER DEFAULT PRIVILEGES IN SCHEMA dunasoft
GRANT SELECT ON TABLES TO anon, authenticated, service_role;
