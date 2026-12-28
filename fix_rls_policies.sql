-- ====================================================================
-- SUPABASE RLS CLEANUP (REPLACES INSECURE PUBLIC/ANON POLICIES)
--
-- Public `anon` access policies (FOR ALL USING (true)) expose teacher
-- password hashes, student biometric embeddings, and attendance logs to
-- anyone on the internet. This app MUST use the server-side `service_role`
-- key via Streamlit secrets instead.
--
-- For a new independent Supabase project, run `supabase_schema.sql`
-- instead. Run this script only if legacy public policies were applied.
-- ====================================================================

-- 1. Enable RLS on all application tables
ALTER TABLE IF EXISTS public.teachers         ENABLE ROW LEVEL SECURITY;
ALTER TABLE IF EXISTS public.students         ENABLE ROW LEVEL SECURITY;
ALTER TABLE IF EXISTS public.subjects         ENABLE ROW LEVEL SECURITY;
ALTER TABLE IF EXISTS public.subject_students ENABLE ROW LEVEL SECURITY;
ALTER TABLE IF EXISTS public.attendance_logs  ENABLE ROW LEVEL SECURITY;

-- 2. Drop legacy public/anon policies created by older scripts
DROP POLICY IF EXISTS "Allow public access to teachers"          ON public.teachers;
DROP POLICY IF EXISTS "Allow public access to students"          ON public.students;
DROP POLICY IF EXISTS "Allow public access to subjects"          ON public.subjects;
DROP POLICY IF EXISTS "Allow public access to subject_students"  ON public.subject_students;
DROP POLICY IF EXISTS "Allow public access to attendance_logs"   ON public.attendance_logs;

DROP POLICY IF EXISTS "Public Anon Access Teachers"              ON public.teachers;
DROP POLICY IF EXISTS "Public Anon Access Students"              ON public.students;
DROP POLICY IF EXISTS "Public Anon Access Subjects"              ON public.subjects;
DROP POLICY IF EXISTS "Public Anon Access Subject Students"      ON public.subject_students;
DROP POLICY IF EXISTS "Public Anon Access Attendance Logs"       ON public.attendance_logs;

-- ACCESS MODEL:
--   Configure `SUPABASE_URL` and your project's `service_role` key as
--   `SUPABASE_KEY` in `.streamlit/secrets.toml` (local, gitignored) or
--   Streamlit Community Cloud -> App Settings -> Secrets.
--   The Python backend bypasses RLS securely on the server side while
--   all unauthenticated public REST API requests remain blocked.
