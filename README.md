# FaceVoxAI — Multi-Modal AI Attendance System

<div align="center">
  <img src="src/assets/logo.png" width="160" style="border-radius: 20px; box-shadow: 0 4px 20px rgba(0,0,0,0.5);" />
  <h3>Multi-Modal Biometric Attendance (Face + Voice + Liveness)</h3>
  <p>
    An AI-assisted, human-in-the-loop attendance management system using dlib 128-D face recognition, Resemblyzer voiceprint verification, passive anti-spoofing liveness detection, quality scoring, and adaptive margin matching.
  </p>

  <br/>

  [![GitHub](https://img.shields.io/badge/GitHub-babaazmath1--hub%2Ffacevoxai--attendance-181717?style=flat&logo=github)](https://github.com/babaazmath1-hub/facevoxai-attendance)
  [![Python](https://img.shields.io/badge/Python-3.10%20%7C%203.11-3776AB?style=flat&logo=python&logoColor=white)](https://python.org)
  [![Streamlit](https://img.shields.io/badge/Streamlit-%3E%3D1.53.0-FF4B4B?style=flat&logo=streamlit&logoColor=white)](https://streamlit.io)

</div>

---

## Biometric Engine Capabilities

### Passive Liveness Detection & Anti-Spoofing
* **FFT Frequency Spectrum Analysis**: Flags abnormal high-frequency patterns (moiré / screen grids) and unnaturally flat textures (printed photos).
* **Skin Chrominance Gamut (YCbCr)**: Checks natural skin chrominance distribution to help reject printed photos and displays.
* **Specular Glare Detection**: Flags high specular reflection and uniform glass glare.
* **Multi-Frame Eye Aspect Ratio (EAR) & Micro-Motion Helper**: `evaluate_multiframe_liveness()` is included in `src/pipelines/liveness_pipeline.py` for multi-frame motion and blink variance checks.

### Face & Voice Quality Assessment
* **Blurriness Check**: Computes Laplacian variance to flag blurry or out-of-focus frames.
* **Lighting & Contrast Evaluation**: Detects underexposed (< 40), overexposed (> 225), and low-contrast frames.
* **Face Resolution / Distance Check**: Ensures bounding box size is large enough for 128-D descriptor extraction.
* **Voice Audio Quality**: Evaluates duration, RMS energy, and estimated Signal-to-Noise Ratio (SNR).

### Adaptive Margin Thresholds & Unknown-Person Rejection
* **Top-1 vs Top-2 Margin Matching**: Evaluates the distance margin between the best match and the runner-up candidate (in addition to an adaptive distance threshold).
* **No Forced Matches**: Faces failing the distance threshold or margin requirement are rejected rather than forced to the nearest student.

### Biometric Metrics Engine (FAR / FRR / EER)
* `src/pipelines/biometric_metrics.py` calculates **False Acceptance Rate (FAR)**, **False Rejection Rate (FRR)**, **Precision**, **Recall**, **F1-Score**, and **Equal Error Rate (EER)** for adaptive threshold calibration.

---

## Key Modules & Features

### Design & Theme
* **Dark & Light Theme Toggle**: Floating top-right toggle (`?theme=light` / `?theme=dark`) with theme defaults in `.streamlit/config.toml`.
* **Animated Gradient & Glassmorphism UI**: Styled cards, glowing camera border on the student login view, and attendance rate color indicators (Good >= 75%, Action needed >= 50%, Warning < 50%).

### Teacher Module
* **Invite-Only Signup**: Teacher registration requires `TEACHER_INVITE_CODE` configured in Streamlit secrets (fails closed when unset) and an 8-character minimum password.
* **Stats Telemetry Banner**: Displays subject count, total enrolled students, and logged sessions.
* **Subject-Scoped Face Analysis**: Upload or capture classroom photos and run multi-face matching strictly against students enrolled in the selected subject owned by the logged-in teacher.
* **Voice Verification Mode**: Record classroom audio, split speech segments via `librosa`, and compare cosine similarities against enrolled students' voice embeddings.
* **Dual Verification Mode**: Combines face recognition and voice matching; flags partial matches (1/2) separately from dual-verified present (2/2).
* **Human-in-the-Loop Review Modal**: Displays Present/Absent summaries and rate percentages for teacher confirmation before saving to Supabase.
* **Visual Analytics & QR Sharing**: Plotly grouped bar charts for attendance trends and shareable join links / QR codes (`?join-code=<SUBJECT_CODE>`).

### Student Module
* **Strict 1:1 FaceID Login**: Requires a valid **Register Number** before face capture is enabled; fetches only that student's `(student_id, face_embedding)` row and compares the submitted face solely against that student (no global 1:N scan or cross-session embedding cache).
* **Opt-In Biometric Consent**: Biometric privacy consent checkbox defaults to unchecked (`False`) during registration.
* **Profile Re-Enrollment & Deregistration**: Update or delete face and voice profiles with live quality/liveness feedback; UI reflects actual database update results.
* **Subject Telemetry & Heatmap**: View enrolled subjects, attendance rates, and a rolling 90-day activity calendar heatmap.

---

## Technology Stack

| Category | Technology | Description |
| --- | --- | --- |
| **Frontend** | Streamlit (`>=1.53.0`) + CSS3 | Responsive UI, dialogs, camera/audio capture |
| **Face Recognition** | `dlib-bin` + `face_recognition_models` | 128-D residual face descriptor extraction |
| **Voice Biometrics** | `Resemblyzer` + PyTorch (CPU) | GE2E speaker embedding encoding |
| **Anti-Spoofing / Liveness** | NumPy / FFT / YCbCr | Passive frequency, chrominance, and glare checks |
| **Audio Processing** | `librosa` (`libsndfile1`, `ffmpeg`) | Audio loading, VAD/splitting, quality checks |
| **Cloud Database** | Supabase (PostgreSQL + RLS) | Independent Postgres backend (5 tables) |
| **Interactive Charts** | `Plotly` | Grouped bar attendance trend charts |
| **QR Codes** | `segno` | Class join link QR code generation |
| **Password Hashing** | `bcrypt` | Salted hashing for teacher credentials |

---

## Project Structure

```text
facevoxai-attendance/
├── app.py                              # Main Streamlit entrypoint
├── requirements.txt                    # Python dependencies (includes CPU PyTorch index)
├── packages.txt                        # Linux system packages (Streamlit Community Cloud)
├── supabase_schema.sql                 # Fresh 5-table schema + indexes + RLS enablement
├── fix_supabase_security.sql           # RLS hardening script for existing databases
├── fix_rls_policies.sql                # Legacy public-policy cleanup script
├── .streamlit/
│   └── config.toml                     # Streamlit theme configuration
├── .gitignore                          # Excludes secrets.toml, .env, __pycache__, venvs
└── src/
    ├── assets/                         # Logo and mascot PNG assets + helper
    ├── components/                     # Header, footer, subject card, dialogs
    ├── database/                       # Safe config loader & scoped Supabase queries
    ├── pipelines/                      # Face, voice, liveness, quality, metrics pipelines
    ├── screens/                        # Home, Student, and Teacher screens
    └── ui/                             # CSS injectors and theme palettes
```

---

## Setup & Installation

### 1. Clone the Repository & Create a Virtual Environment
Python **3.11** (or 3.10) is recommended for wheel compatibility with `resemblyzer`, `webrtcvad`, and `face_recognition_models` (`setuptools<70.0.0`).

```bash
git clone https://github.com/babaazmath1-hub/facevoxai-attendance.git
cd facevoxai-attendance

python -m venv .venv
# Windows:
.venv\Scripts\activate
# macOS / Linux:
source .venv/bin/activate
```

### 2. Install Dependencies
On Debian/Ubuntu Linux (or Streamlit Community Cloud), install the system packages listed in `packages.txt` (`build-essential`, `libsndfile1`, `ffmpeg`).

```bash
pip install -r requirements.txt
```

`requirements.txt` includes `--extra-index-url https://download.pytorch.org/whl/cpu` and `torch>=2.0.0` so PyTorch resolves CPU-only builds when available.

### 3. Set Up Your Own Supabase Project
1. Create a new project in [Supabase](https://supabase.com/dashboard).
2. Open **SQL Editor → New Query**, paste the contents of `supabase_schema.sql`, and run it. This creates all 5 required tables (`teachers`, `students`, `subjects`, `subject_students`, `attendance_logs`), foreign keys, unique constraints, indexes, and enables Row Level Security (RLS) with **no** public `anon` policies.
3. Copy your project's **Project URL** (`https://<your-project-ref>.supabase.co` — **without** `/rest/v1/` or a trailing slash) and your project's server-side secret / `service_role` key.

> Do **not** enable public `anon` read/write policies on these tables; teacher password hashes and student biometric embeddings must stay blocked from public REST access.

### 4. Configure Streamlit Secrets
Create `.streamlit/secrets.toml` locally (already listed in `.gitignore` — never commit it to Git):

```toml
SUPABASE_URL = "https://<your-project-ref>.supabase.co"
SUPABASE_KEY = "<your-service-role-or-secret-key>"
TEACHER_INVITE_CODE = "<your-strong-random-invite-code>"
```

| Secret Name | Purpose |
| --- | --- |
| `SUPABASE_URL` | Root URL of your Supabase project (`https://<your-project-ref>.supabase.co`, no `/rest/v1/` or trailing slash) |
| `SUPABASE_KEY` | Server-side `service_role` / `sb_secret_...` key for Python backend access |
| `TEACHER_INVITE_CODE` | Administrator invite code required to register teacher accounts (registration stays disabled if unset) |

If secrets are missing or the database is unreachable, the app falls back to offline demo mode instead of crashing on startup.

### 5. Run Locally
```bash
streamlit run app.py
```

---

## Deploying to Streamlit Community Cloud (Setup Steps)

1. Push your own copy of this repository to `https://github.com/babaazmath1-hub/facevoxai-attendance` (confirm `.streamlit/secrets.toml` is not committed).
2. In Streamlit Community Cloud, create a new app pointing to:
   - Repository: `babaazmath1-hub/facevoxai-attendance`
   - Main file path: `app.py`
   - Advanced settings → Python version: **3.11** (recommended)
3. Open **App Settings → Secrets** and paste the same three keys (`SUPABASE_URL`, `SUPABASE_KEY`, `TEACHER_INVITE_CODE`) using your own Supabase credentials.
4. During the first build, verify the logs install CPU-only `torch` cleanly, a recent `supabase` SDK supporting your key format, and stay within the platform's memory limits.

---

## Security & Privacy Notes

* **RLS vs. `service_role`:** Enabling RLS with no public policies blocks external unauthenticated REST API access. Because the Streamlit backend uses the server-side `service_role` / secret key, **database queries inside Python bypass RLS** — therefore, teacher/subject ownership checks, enrollment validation, strict 1:1 student FaceID lookup, and minimal column selection are enforced in the Python application layer (`src/database/db.py`).
* **Session Minimization:** Teacher password hashes and raw student face/voice embeddings are stripped before values are stored in `st.session_state`.
* **Biometric Processing:** Raw photos and audio recordings are processed in memory and not saved to disk; only mathematical embeddings are stored in Supabase.
* **HTML Escaping:** Dynamic subject and dashboard labels rendered with `unsafe_allow_html=True` are escaped using `html.escape()`.
* **Operational Limits:** On public deployments, consider monitoring memory usage (especially when loading `torch` + `resemblyzer` + `dlib` together) and migrating authentication to Supabase Auth or a dedicated authenticated API for database-enforced per-user isolation.

---

## Attribution
Originally inspired by FaceVoxAI (Muzamil and team). This repository is maintained independently for separate configuration and deployment.
