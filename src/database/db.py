import re
from src.database.config import supabase
import bcrypt
import numpy as np

REGISTER_NUMBER_PATTERN = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._/-]{1,49}$")


def is_valid_register_number(register_number):
    """Validate institutional register/roll number format before any DB lookup."""
    if not isinstance(register_number, str):
        return False
    val = register_number.strip()
    return bool(REGISTER_NUMBER_PATTERN.fullmatch(val))


def hash_pass(pwd):
    return bcrypt.hashpw(pwd.encode(), bcrypt.gensalt()).decode()


def check_pass(pwd, hashed):
    if not pwd or not hashed:
        return False
    return bcrypt.checkpw(pwd.encode(), hashed.encode())


def sanitize_teacher_session(row):
    """Return an allow-listed teacher dict with no password hash."""
    if not row:
        return None
    return {
        "teacher_id": row.get("teacher_id"),
        "username": row.get("username"),
        "name": row.get("name"),
    }


def sanitize_student_session(row):
    """Return an allow-listed student dict with no raw biometric embeddings."""
    if not row:
        return None
    return {
        "student_id": row.get("student_id"),
        "name": row.get("name"),
        "register_number": row.get("register_number"),
        "has_face": bool(row.get("face_embedding")),
        "has_voice": bool(row.get("voice_embedding")),
    }


def check_teacher_exists(username):
    # Check for unique username, returns True when username is already taken
    try:
        response = supabase.table("teachers").select("username").eq("username", username).execute()
        return len(response.data or []) > 0
    except Exception:
        print("Error checking teacher existence.")
        return False


def create_teacher(username, password, name):
    try:
        data = {"username": username, "password": hash_pass(password), "name": name}
        response = supabase.table("teachers").insert(data).execute()
        return response.data or []
    except Exception:
        print("Error creating teacher.")
        return []


def teacher_login(username, password):
    try:
        response = (
            supabase.table("teachers")
            .select("teacher_id, username, name, password")
            .eq("username", username)
            .execute()
        )
        if response.data:
            teacher = response.data[0]
            if check_pass(password, teacher.get("password", "")):
                return sanitize_teacher_session(teacher)
        return None
    except Exception:
        print("Error logging in teacher.")
        return None


def get_all_students():
    """Legacy full-table helper. Avoid calling from login or teacher attendance flows."""
    try:
        response = supabase.table("students").select("*").execute()
        return response.data or []
    except Exception:
        print("Error fetching students.")
        return []


def get_student_face_candidates(register_number):
    """
    STRICT 1:1 lookup: require a valid register_number and fetch ONLY that single
    student's minimal columns (student_id, face_embedding). Never performs a global
    student scan and returns [] immediately for missing/empty/invalid inputs.
    """
    if not is_valid_register_number(register_number):
        return []
    reg_clean = register_number.strip()
    try:
        response = (
            supabase.table("students")
            .select("student_id, face_embedding")
            .eq("register_number", reg_clean)
            .not_.is_("face_embedding", "null")
            .limit(1)
            .execute()
        )
        rows = [
            row for row in (response.data or [])
            if row.get("student_id") is not None and row.get("face_embedding")
        ]
        return rows[:1]
    except Exception:
        print("Error fetching student face candidate.")
        return []


def get_student_profile(student_id):
    """Fetch a single student's profile and return a sanitized dict (no embeddings)."""
    try:
        response = (
            supabase.table("students")
            .select("student_id, name, register_number, face_embedding, voice_embedding")
            .eq("student_id", student_id)
            .limit(1)
            .execute()
        )
        if response.data:
            return sanitize_student_session(response.data[0])
        return None
    except Exception:
        print("Error fetching student profile.")
        return None


def verify_teacher_owns_subject(teacher_id, subject_id):
    """Application-layer ownership check (required because service_role bypasses RLS)."""
    if teacher_id is None or subject_id is None:
        return False
    try:
        response = (
            supabase.table("subjects")
            .select("subject_id")
            .eq("subject_id", subject_id)
            .eq("teacher_id", teacher_id)
            .limit(1)
            .execute()
        )
        return len(response.data or []) > 0
    except Exception:
        print("Error verifying subject ownership.")
        return False


def get_enrolled_students_for_teacher_subject(
    teacher_id,
    subject_id,
    include_face=False,
    include_voice=False,
):
    """
    Fetch only enrolled students for a subject owned by teacher_id, selecting
    only the biometric columns needed by the calling workflow.
    """
    if not verify_teacher_owns_subject(teacher_id, subject_id):
        return []
    cols = ["student_id", "name", "register_number"]
    if include_face:
        cols.append("face_embedding")
    if include_voice:
        cols.append("voice_embedding")
    select_expr = f"student_id, students({', '.join(cols)})"
    try:
        response = (
            supabase.table("subject_students")
            .select(select_expr)
            .eq("subject_id", subject_id)
            .execute()
        )
        return response.data or []
    except Exception:
        print("Error fetching enrolled students.")
        return []


def _clean_embedding(embedding):
    if embedding is None:
        return None
    if isinstance(embedding, np.ndarray):
        embedding = embedding.tolist()
    if isinstance(embedding, list):
        return [float(x) for x in embedding]
    return embedding


def create_student(new_name, register_number=None, face_embedding=None, voice_embedding=None):
    try:
        clean_face = _clean_embedding(face_embedding)
        clean_voice = _clean_embedding(voice_embedding)
        data = {"name": new_name, "face_embedding": clean_face, "voice_embedding": clean_voice}
        if register_number:
            data["register_number"] = str(register_number).strip()
        try:
            response = supabase.table("students").insert(data).execute()
            return response.data or []
        except Exception as insert_err:
            # Fallback if register_number column is not in DB schema cache yet
            if "register_number" in data:
                data.pop("register_number")
                response = supabase.table("students").insert(data).execute()
                return response.data or []
            raise insert_err
    except Exception:
        print("Error creating student.")
        return []


def update_student_voice(student_id, voice_embedding):
    try:
        clean_voice = _clean_embedding(voice_embedding)
        response = (
            supabase.table("students")
            .update({"voice_embedding": clean_voice})
            .eq("student_id", student_id)
            .execute()
        )
        return response.data or []
    except Exception:
        print("Error updating student voice.")
        return []


def update_student_face(student_id, face_embedding):
    try:
        clean_face = _clean_embedding(face_embedding)
        response = (
            supabase.table("students")
            .update({"face_embedding": clean_face})
            .eq("student_id", student_id)
            .execute()
        )
        return response.data or []
    except Exception:
        print("Error updating student face.")
        return []


def create_subject(subject_code, name, section, teacher_id):
    try:
        data = {
            "subject_code": subject_code,
            "name": name,
            "section": section,
            "teacher_id": teacher_id,
        }
        response = supabase.table("subjects").insert(data).execute()
        return response.data or []
    except Exception:
        print("Error creating subject.")
        return []


def get_teacher_subjects(teacher_id):
    try:
        response = (
            supabase.table("subjects")
            .select("*, subject_students(count), attendance_logs(timestamp)")
            .eq("teacher_id", teacher_id)
            .execute()
        )
        subjects = response.data or []

        for sub in subjects:
            subj_students = sub.get("subject_students")
            if isinstance(subj_students, list) and len(subj_students) > 0:
                sub["total_students"] = subj_students[0].get("count", 0)
            elif isinstance(subj_students, dict):
                sub["total_students"] = subj_students.get("count", 0)
            else:
                sub["total_students"] = 0

            attendance = sub.get("attendance_logs", [])
            unique_sessions = (
                len(
                    set(
                        log["timestamp"]
                        for log in attendance
                        if isinstance(log, dict) and log.get("timestamp")
                    )
                )
                if isinstance(attendance, list)
                else 0
            )
            sub["total_classes"] = unique_sessions

            sub.pop("subject_students", None)
            sub.pop("attendance_logs", None)

        return subjects
    except Exception:
        print("Error getting teacher subjects.")
        return []


def enroll_student_to_subject(student_id, subject_id):
    try:
        data = {"student_id": student_id, "subject_id": subject_id}
        response = supabase.table("subject_students").insert(data).execute()
        return response.data or []
    except Exception:
        print("Error enrolling student to subject.")
        return []


def unenroll_student_to_subject(student_id, subject_id):
    try:
        response = (
            supabase.table("subject_students")
            .delete()
            .eq("student_id", student_id)
            .eq("subject_id", subject_id)
            .execute()
        )
        return response.data or []
    except Exception:
        print("Error unenrolling student from subject.")
        return []


def get_student_subjects(student_id):
    try:
        response = (
            supabase.table("subject_students")
            .select("*, subjects(*)")
            .eq("student_id", student_id)
            .execute()
        )
        return response.data or []
    except Exception:
        print("Error getting student subjects.")
        return []


def get_student_attendance(student_id):
    try:
        response = (
            supabase.table("attendance_logs")
            .select("*, subjects(*)")
            .eq("student_id", student_id)
            .execute()
        )
        return response.data or []
    except Exception:
        print("Error getting student attendance.")
        return []


def create_attendance(logs):
    try:
        response = supabase.table("attendance_logs").insert(logs).execute()
        return response.data or []
    except Exception:
        print("Error creating attendance.")
        return []


def create_attendance_for_teacher_subject(teacher_id, subject_id, logs):
    """
    Verify teacher_id owns subject_id and only allow attendance rows for students
    actually enrolled in that subject (enforced server-side in Python because
    service_role bypasses RLS).
    """
    if not logs or not verify_teacher_owns_subject(teacher_id, subject_id):
        return []
    try:
        enrolled_res = (
            supabase.table("subject_students")
            .select("student_id")
            .eq("subject_id", subject_id)
            .execute()
        )
        enrolled_ids = {
            row["student_id"]
            for row in (enrolled_res.data or [])
            if row.get("student_id") is not None
        }
        if not enrolled_ids:
            return []
        safe_logs = []
        for entry in logs:
            sid = entry.get("student_id")
            if sid in enrolled_ids:
                safe_logs.append(
                    {
                        "student_id": sid,
                        "subject_id": subject_id,
                        "timestamp": entry.get("timestamp"),
                        "is_present": bool(entry.get("is_present")),
                    }
                )
        if not safe_logs:
            return []
        response = supabase.table("attendance_logs").insert(safe_logs).execute()
        return response.data or []
    except Exception:
        print("Error creating scoped attendance.")
        return []


def get_attendance_for_teacher(teacher_id):
    try:
        response = (
            supabase.table("attendance_logs")
            .select("*, subjects!inner(*)")
            .eq("subjects.teacher_id", teacher_id)
            .execute()
        )
        return response.data or []
    except Exception:
        print("Error getting attendance for teacher.")
        return []
