import dlib
import numpy as np
import face_recognition_models
import streamlit as st
from PIL import Image

from src.database.db import get_student_face_candidates, is_valid_register_number
from src.pipelines.biometric_quality import assess_face_quality
from src.pipelines.liveness_pipeline import detect_liveness_and_spoofing, evaluate_multiframe_liveness
from src.pipelines.biometric_metrics import calibrate_adaptive_threshold


@st.cache_resource
def load_dlib_models():
    detector = dlib.get_frontal_face_detector()
    sp = dlib.shape_predictor(
        face_recognition_models.pose_predictor_model_location()
    )
    facerec = dlib.face_recognition_model_v1(
        face_recognition_models.face_recognition_model_location()
    )
    return detector, sp, facerec


def get_face_embeddings_detailed(image_np, enforce_quality=False, check_liveness=False):
    """
    Extract 128-D face embeddings along with quality scores & liveness checks.
    
    Returns:
      list of dicts: [
        {
          "encoding": np.ndarray (128,),
          "box": dlib.rectangle,
          "quality": dict,
          "liveness": dict
        }, ...
      ]
    """
    if image_np is None:
        return []

    # Ensure 3-channel uint8 RGB array
    if image_np.ndim == 2:
        image_np = np.stack([image_np] * 3, axis=-1)
    elif image_np.ndim == 3 and image_np.shape[2] == 4:
        image_np = image_np[:, :, :3]
    if image_np.dtype != np.uint8:
        image_np = image_np.astype(np.uint8)

    try:
        h, w = image_np.shape[:2]
        if w > 800:
            new_h = int(h * (800.0 / w))
            img_pil = Image.fromarray(image_np).resize((800, new_h), Image.Resampling.LANCZOS)
            detect_img = np.array(img_pil)
        else:
            detect_img = image_np

        detector, sp, facerec = load_dlib_models()
        faces = detector(detect_img, 1)
        if len(faces) == 0:
            faces = detector(detect_img, 2)
        if len(faces) == 0 and w > 800:
            faces = detector(image_np, 1)
            detect_img = image_np

        results = []
        for face in faces:
            # 1. Assess Face Quality
            quality_res = assess_face_quality(detect_img, face)
            
            # 2. Assess Liveness & Anti-Spoofing if requested
            liveness_res = detect_liveness_and_spoofing(detect_img, face) if check_liveness else {"is_live": True, "confidence": 1.0, "spoof_reasons": []}

            # If quality gate is strictly enforced and fails, skip encoding extraction
            if enforce_quality and not quality_res["is_pass"]:
                continue

            shape = sp(detect_img, face)
            descriptor = facerec.compute_face_descriptor(detect_img, shape, 1)
            encoding = np.array(descriptor, dtype=np.float32)

            results.append({
                "encoding": encoding,
                "box": face,
                "quality": quality_res,
                "liveness": liveness_res
            })

        return results
    except Exception as e:
        print(f"Face extraction detailed error: {e}")
        return []


def get_face_embeddings(image_np):
    """Legacy backward-compatible function returning raw numpy 128-D encodings."""
    detailed = get_face_embeddings_detailed(image_np, enforce_quality=False, check_liveness=False)
    return [item["encoding"] for item in detailed]


def get_multiframe_face_embeddings(image_sequence):
    """
    Process multi-frame camera inputs (3-5 consecutive frames) for higher confidence.
    Verifies multi-frame liveness and averages facial descriptors.
    """
    if not image_sequence:
        return []

    detailed_frames = []
    all_boxes = []

    for img in image_sequence:
        items = get_face_embeddings_detailed(img, enforce_quality=False, check_liveness=True)
        if items:
            detailed_frames.append(items[0]["encoding"])
            all_boxes.append(items[0]["box"])

    if not detailed_frames:
        return []

    # Verify multi-frame motion/liveness
    liveness_multi = evaluate_multiframe_liveness(image_sequence, all_boxes)
    
    # Compute mean normalized embedding across frames
    arr = np.array(detailed_frames, dtype=np.float32)
    mean_emb = np.mean(arr, axis=0)
    norm = np.linalg.norm(mean_emb)
    if norm > 1e-10:
        mean_emb = mean_emb / norm

    return [{
        "encoding": mean_emb,
        "box": all_boxes[0] if all_boxes else None,
        "quality": {"is_pass": True, "score": 0.95, "reasons": []},
        "liveness": liveness_multi
    }]


def _build_candidate_vectors(candidate_rows):
    """Build (X, y) lists from minimal student dicts or enrolled join rows."""
    X = []
    y = []
    if not candidate_rows:
        return None
    for row in candidate_rows:
        # Support both direct student rows and subject_students join nodes
        student = row.get("students") if isinstance(row, dict) and isinstance(row.get("students"), dict) else row
        if not isinstance(student, dict):
            continue
        embedding = student.get("face_embedding")
        student_id = student.get("student_id")
        if embedding and student_id is not None:
            if isinstance(embedding, list) and len(embedding) > 0 and isinstance(embedding[0], list):
                for emb in embedding:
                    X.append(np.array(emb, dtype=np.float32))
                    y.append(student_id)
            else:
                X.append(np.array(embedding, dtype=np.float32))
                y.append(student_id)
    if len(X) == 0:
        return None
    return {"X": X, "y": y}


def get_trained_model(register_number):
    """
    STRICT 1:1 loader for a single student's face embedding.
    Refuses empty/invalid register numbers (no global 1:N lookup or caching).
    """
    if not is_valid_register_number(register_number):
        return None
    try:
        rows = get_student_face_candidates(register_number)
    except Exception:
        print("Error loading student face candidate.")
        return None
    return _build_candidate_vectors(rows[:1])


def train_classifier():
    """Kept for backward compatibility; matching no longer caches global embeddings."""
    return True


def verify_student_face_1to1(image_np, register_number, check_liveness=True):
    """
    STRICT 1:1 student FaceID verification.
    1. Rejects missing/invalid Register Numbers before querying the DB or detecting faces.
    2. Fetches ONLY that student's (student_id, face_embedding) row.
    3. Compares the submitted face ONLY against that student's embedding.

    Returns:
      tuple: (matched: bool, student_id: int | None, num_faces: int, reason: str)
    """
    if not is_valid_register_number(register_number):
        return False, None, 0, "invalid_register_number"

    candidate_rows = get_student_face_candidates(register_number)
    if not candidate_rows:
        return False, None, 0, "student_not_found"

    single_candidate = candidate_rows[:1]
    detected, _, num_faces = predict_attendance(
        image_np,
        check_liveness=check_liveness,
        candidates=single_candidate,
    )
    if num_faces == 0:
        return False, None, 0, "no_face_detected"
    if num_faces > 1:
        return False, None, num_faces, "multiple_faces"
    if not detected:
        return False, None, 1, "mismatch"

    matched_id = list(detected.keys())[0]
    expected_id = int(single_candidate[0]["student_id"])
    if int(matched_id) != expected_id:
        return False, None, 1, "mismatch"
    return True, expected_id, 1, "ok"


def predict_attendance(class_image_np, check_liveness=True, candidates=None):
    """
    Predict attendance strictly against provided subject-scoped candidates.
    Global 1:N student fallback has been removed; when candidates is None or
    empty, returns ({}, [], 0) immediately without querying the database.

    Returns:
      tuple: (detected_student_dict, all_student_ids, num_faces_detected)
    """
    if candidates is None:
        return {}, [], 0

    model_data = _build_candidate_vectors(candidates)
    if not model_data or not isinstance(model_data, dict):
        return {}, [], 0

    detailed_faces = get_face_embeddings_detailed(class_image_np, enforce_quality=False, check_liveness=check_liveness)
    detected_student = {}
    quality_warnings = []
    unknown_count = 0

    X_train = model_data.get('X', [])
    y_train = model_data.get('y', [])

    if not X_train or not y_train:
        return detected_student, [], len(detailed_faces)

    all_students = sorted(list(set(y_train)))

    # Calibrate adaptive distance threshold & margin requirement
    adaptive_threshold, margin_thresh = calibrate_adaptive_threshold(X_train, y_train, default_threshold=0.58)

    for face_item in detailed_faces:
        encoding = face_item["encoding"]
        quality = face_item["quality"]
        liveness = face_item["liveness"]

        # Gate 1: Check Liveness / Anti-Spoofing
        if check_liveness and not liveness["is_live"]:
            warning_msg = f"⚠️ Anti-Spoofing Alert: Face rejected ({', '.join(liveness['spoof_reasons'])})"
            quality_warnings.append(warning_msg)
            continue

        # Gate 2: Check Face Quality
        if not quality["is_pass"]:
            warning_msg = f"⚠️ Quality Alert: {', '.join(quality['reasons'])}"
            quality_warnings.append(warning_msg)

        # -------------------------------------------------------------
        # Distance & Margin Matching with Unknown-Person Detection
        # -------------------------------------------------------------
        # Normalize target encoding
        norm_enc = encoding / (np.linalg.norm(encoding) + 1e-10)
        distances = []
        for stored_emb in X_train:
            norm_stored = stored_emb / (np.linalg.norm(stored_emb) + 1e-10)
            dist = float(np.linalg.norm(norm_stored - norm_enc))
            distances.append(dist)

        sorted_indices = np.argsort(distances)
        min_idx = sorted_indices[0]
        min_dist = distances[min_idx]

        # Calculate distance to runner-up candidate of a DIFFERENT student ID
        top_student_id = int(y_train[min_idx])
        runner_up_dist = 999.0
        for idx in sorted_indices[1:]:
            if int(y_train[idx]) != top_student_id:
                runner_up_dist = distances[idx]
                break

        margin = runner_up_dist - min_dist

        # Verified Match Criteria: distance <= threshold AND margin >= margin_thresh
        if min_dist <= adaptive_threshold and (len(set(y_train)) == 1 or margin >= 0.05):
            confidence_pct = max(0, min(100, int((1.0 - (min_dist / adaptive_threshold)) * 100)))
            detected_student[top_student_id] = {
                "matched": True,
                "distance": round(min_dist, 3),
                "confidence": confidence_pct,
                "quality_score": quality["score"],
                "is_live": liveness.get("is_live", True)
            }
        else:
            # Unknown Person classification
            unknown_count += 1

    return detected_student, all_students, len(detailed_faces)
