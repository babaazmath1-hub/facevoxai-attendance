import numpy as np
from itertools import combinations
import streamlit as st


def evaluate_matching_performance(X_embeddings, y_labels, thresholds=None):
    """
    Evaluate Biometric Matching Performance metrics:
      - FAR (False Acceptance Rate)
      - FRR (False Rejection Rate)
      - Precision, Recall, F1-Score
      - Equal Error Rate (EER) threshold calibration
    
    Args:
      X_embeddings: list or np.ndarray of 128-D face embeddings (or voice embeddings)
      y_labels: list of student IDs corresponding to each embedding
      thresholds: list of distance thresholds to evaluate
      
    Returns:
      dict: {
          "optimal_threshold": float,
          "eer": float,
          "best_f1": float,
          "metrics_by_threshold": list[dict]
      }
    """
    if not X_embeddings or not y_labels or len(X_embeddings) < 2:
        return {
            "optimal_threshold": 0.60,
            "eer": 0.0,
            "best_f1": 0.0,
            "metrics_by_threshold": []
        }

    X = [np.array(e, dtype=np.float32) for e in X_embeddings]
    y = list(y_labels)

    # Normalize vectors
    X_norm = []
    for vec in X:
        norm = np.linalg.norm(vec)
        X_norm.append(vec / norm if norm > 1e-10 else vec)

    # Generate all pairwise comparisons
    indices = list(range(len(y)))
    pairs = list(combinations(indices, 2))

    pos_distances = [] # Same person
    neg_distances = [] # Different persons

    for i, j in pairs:
        dist = float(np.linalg.norm(X_norm[i] - X_norm[j]))
        if y[i] == y[j]:
            pos_distances.append(dist)
        else:
            neg_distances.append(dist)

    if not pos_distances or not neg_distances:
        return {
            "optimal_threshold": 0.60,
            "eer": 0.0,
            "best_f1": 1.0 if pos_distances else 0.0,
            "metrics_by_threshold": []
        }

    if thresholds is None:
        thresholds = np.linspace(0.30, 0.90, 61)

    results = []
    best_f1 = -1.0
    optimal_thresh = 0.60
    min_far_frr_diff = 1.0
    eer_val = 0.0

    num_pos = len(pos_distances)
    num_neg = len(neg_distances)

    for t in thresholds:
        # Distance <= t means predicted MATCH
        tp = sum(1 for d in pos_distances if d <= t) # True Positives
        fn = num_pos - tp                            # False Negatives
        fp = sum(1 for d in neg_distances if d <= t) # False Positives
        tn = num_neg - fp                            # True Negatives

        far = fp / float(num_neg) if num_neg > 0 else 0.0 # False Acceptance Rate
        frr = fn / float(num_pos) if num_pos > 0 else 0.0 # False Rejection Rate

        precision = tp / float(tp + fp) if (tp + fp) > 0 else 0.0
        recall = tp / float(tp + fn) if (tp + fn) > 0 else 0.0
        f1 = (2 * precision * recall) / (precision + recall) if (precision + recall) > 0 else 0.0

        diff = abs(far - frr)
        if diff < min_far_frr_diff:
            min_far_frr_diff = diff
            eer_val = (far + frr) / 2.0

        if f1 > best_f1:
            best_f1 = f1
            optimal_thresh = float(t)

        results.append({
            "threshold": round(float(t), 3),
            "far": round(far, 4),
            "frr": round(frr, 4),
            "precision": round(precision, 4),
            "recall": round(recall, 4),
            "f1": round(f1, 4),
            "tp": tp,
            "fp": fp,
            "fn": fn,
            "tn": tn
        })

    return {
        "optimal_threshold": round(optimal_thresh, 3),
        "eer": round(eer_val, 4),
        "best_f1": round(best_f1, 4),
        "metrics_by_threshold": results
    }


def calibrate_adaptive_threshold(X_embeddings, y_labels, default_threshold=0.60):
    """
    Compute adaptive distance threshold and margin requirement for database embeddings.
    """
    res = evaluate_matching_performance(X_embeddings, y_labels)
    opt_t = res.get("optimal_threshold", default_threshold)
    
    # Margin requirement (difference between top-1 and top-2 distances)
    # Recommended margin ratio is 0.12 - 0.15
    margin_threshold = 0.12
    return opt_t, margin_threshold
