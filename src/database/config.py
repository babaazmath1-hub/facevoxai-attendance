import hmac
import streamlit as st
from supabase import create_client

# Read credentials safely so missing secrets trigger offline mode instead of crashing.
try:
    url = st.secrets.get("SUPABASE_URL", "")
    key = st.secrets.get("SUPABASE_KEY", "")
except Exception:
    url = ""
    key = ""

try:
    _teacher_invite_code = st.secrets.get("TEACHER_INVITE_CODE", "")
except Exception:
    _teacher_invite_code = ""

url = url.strip() if isinstance(url, str) else ""
key = key.strip() if isinstance(key, str) else ""
_teacher_invite_code = (
    _teacher_invite_code.strip() if isinstance(_teacher_invite_code, str) else ""
)


def is_teacher_registration_enabled() -> bool:
    """Teacher registration is fail-closed unless a non-placeholder invite code is configured."""
    return bool(_teacher_invite_code) and "your_invite" not in _teacher_invite_code.lower()


def verify_teacher_invite_code(submitted_code: str) -> bool:
    """Constant-time check against the configured server-side invite code."""
    if not is_teacher_registration_enabled():
        return False
    if not isinstance(submitted_code, str) or not submitted_code.strip():
        return False
    return hmac.compare_digest(submitted_code.strip(), _teacher_invite_code)

# Simple mock classes to prevent crashes when database is not configured yet
class MockTable:
    def __init__(self, table_name=""):
        self.table_name = table_name

    def __getattr__(self, name):
        def dummy_method(*args, **kwargs):
            return self
        return dummy_method

    def select(self, *args, **kwargs): return self
    def eq(self, *args, **kwargs): return self
    def insert(self, *args, **kwargs): return self
    def delete(self, *args, **kwargs): return self
    def update(self, *args, **kwargs): return self
    def execute(self):
        class Response:
            data = []
        return Response()

class MockSupabaseClient:
    def table(self, name):
        return MockTable(name)

supabase = None
is_connected = False

if url and key and url.startswith("https://") and "your_supabase" not in url.lower():
    try:
        supabase = create_client(url, key)
        # Test connection health to catch paused/unreachable projects without exposing credentials.
        try:
            supabase.table("students").select("student_id").limit(1).execute()
            is_connected = True
        except Exception:
            print("Supabase connection test failed; falling back to offline mode.")
            is_connected = False
    except Exception:
        print("Supabase client initialization failed; falling back to offline mode.")

if not is_connected:
    supabase = MockSupabaseClient()