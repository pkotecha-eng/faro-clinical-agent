-- FARO: table privileges for the service role
-- db.py updates report_generated, report_downloaded and feedback with the service
-- role key, filtering on session_id. Without these privileges the updates fail with
-- 42501 permission denied. Applied to the production database on 2026-12-08.
-- Do not grant select to anon: faro_sessions holds patients' medical details.

grant select, update on public.faro_sessions to service_role;
