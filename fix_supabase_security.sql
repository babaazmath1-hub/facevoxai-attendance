-- ====================================================================
-- SUPABASE SECURITY HARDENING & RLS ENABLEMENT SCRIPT
-- Target Tables: teachers, students, subjects, subject_students, attendance_logs
-- ====================================================================

-- Step 1: Enable Row Level Security (RLS) on all public tables
-- This satisfies Supabase's `rls_disabled_in_public` & `sensitive_columns_exposed`
-- checks and blocks all unauthenticated anonymous API access via PostgREST.
ALTER TABLE IF EXISTS public.teachers         ENABLE ROW LEVEL SECURITY;
ALTER TABLE IF EXISTS public.students         ENABLE ROW LEVEL SECURITY;
ALTER TABLE IF EXISTS public.subjects         ENABLE ROW LEVEL SECURITY;
ALTER TABLE IF EXISTS public.subject_students ENABLE ROW LEVEL SECURITY;
ALTER TABLE IF EXISTS public.attendance_logs  ENABLE ROW LEVEL SECURITY;

-- Step 2: Drop any legacy insecure public/anon policies (both naming sets)
DROP POLICY IF EXISTS "Public Anon Access Teachers"              ON public.teachers;
DROP POLICY IF EXISTS "Public Anon Access Students"              ON public.students;
DROP POLICY IF EXISTS "Public Anon Access Subjects"              ON public.subjects;
DROP POLICY IF EXISTS "Public Anon Access Subject Students"      ON public.subject_students;
DROP POLICY IF EXISTS "Public Anon Access Attendance Logs"       ON public.attendance_logs;

DROP POLICY IF EXISTS "Allow public access to teachers"          ON public.teachers;
DROP POLICY IF EXISTS "Allow public access to students"          ON public.students;
DROP POLICY IF EXISTS "Allow public access to subjects"          ON public.subjects;
DROP POLICY IF EXISTS "Allow public access to subject_students"  ON public.subject_students;
DROP POLICY IF EXISTS "Allow public access to attendance_logs"   ON public.attendance_logs;

-- SECURE SERVER-SIDE ACCESS MODEL:
-- 1. Run `supabase_schema.sql` first on a brand-new Supabase project
--    (or run this script on an existing project to harden RLS).
-- 2. In `.streamlit/secrets.toml` (local, gitignored) or Streamlit
--    Community Cloud -> App Settings -> Secrets, set:
--      SUPABASE_URL = "https://<your-project-ref>.supabase.co"
--      SUPABASE_KEY = "<your-service-role-key>"
-- 3. The `service_role` key is used strictly by the Python backend on
--    the server side to bypass RLS safely, while all public/anon REST
--    API requests from the internet remain blocked.
-- 4. Never commit `.streamlit/secrets.toml` or share your `service_role` key.
