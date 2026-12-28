from resemblyzer import VoiceEncoder, preprocess_wav
import numpy as np
import io
import librosa
import streamlit as st

from src.pipelines.biometric_quality import assess_voice_quality


@st.cache_resource
def load_voice_encoder():
    return VoiceEncoder()


def _normalize(vec):
    """L2-normalize a vector for proper cosine similarity via np.dot."""
    arr = np.array(vec, dtype=np.float32)
    norm = np.linalg.norm(arr)
    if norm < 1e-10:
        return arr
    return arr / norm


def get_voice_embedding(audio_bytes):
    """Extract voice embedding with audio quality validation."""
    if not audio_bytes:
        st.warning("No audio data received.")
        return None
    try:
        encoder = load_voice_encoder()
        audio, sr = librosa.load(io.BytesIO(audio_bytes), sr=16000)
        
        # Audio Quality Assessment
        quality_res = assess_voice_quality(audio, sr)
        if not quality_res["is_pass"]:
            st.warning(f"⚠️ Audio Quality Warning: {', '.join(quality_res['reasons'])}")

        wav = preprocess_wav(audio)
        if len(wav) < sr * 0.5:
            st.warning("Recorded speech is too short for reliable speaker verification.")
            return None

        embedding = encoder.embed_utterance(wav)
        return embedding.tolist()
    except Exception as e:
        st.error(f"Voice embedding error: {e}")
        return None


def identify_speaker(new_embedding, candidates_dict):
    """Compare a new voice embedding against candidate embeddings and return cosine similarity scores."""
    if new_embedding is None or not candidates_dict:
        return {}

    new_vec = _normalize(new_embedding)
    scores = {}

    for sid, stored_embedding in candidates_dict.items():
        if stored_embedding:
            # Handle single embedding or list of multiple sample embeddings
            if isinstance(stored_embedding, list) and len(stored_embedding) > 0 and isinstance(stored_embedding[0], list):
                sample_scores = [float(np.dot(new_vec, _normalize(sample))) for sample in stored_embedding]
                max_score = max(sample_scores)
                scores[sid] = max_score
            else:
                stored_vec = _normalize(stored_embedding)
                similarity = float(np.dot(new_vec, stored_vec))
                scores[sid] = similarity
        else:
            scores[sid] = 0.0

    return scores


def process_bulk_audio(audio_bytes, candidates_dict, threshold=0.68, adaptive_threshold=None):
    """
    Process classroom audio recording with voice quality gates, speaker segment isolation,
    and adaptive margin match classification.
    """
    if adaptive_threshold is not None:
        threshold = adaptive_threshold
    else:
        adaptive_threshold = threshold

    if not audio_bytes or not candidates_dict:
        return {}

    try:
        encoder = load_voice_encoder()
        audio, sr = librosa.load(io.BytesIO(audio_bytes), sr=16000)

        if len(audio) == 0:
            st.warning("Audio recording is empty. Please record again.")
            return {}

        quality_res = assess_voice_quality(audio, sr)
        if not quality_res["is_pass"]:
            st.warning(f"⚠️ Voice Analysis Note: {', '.join(quality_res['reasons'])}")

        detected_scores = {sid: 0.0 for sid in candidates_dict.keys()}

        def evaluate_chunk(chunk_audio):
            try:
                wav = preprocess_wav(chunk_audio)
                if len(wav) < sr * 0.4:
                    return
                emb = encoder.embed_utterance(wav)
                scores = identify_speaker(emb.tolist(), candidates_dict)
                if not scores:
                    return

                # Record highest similarity score achieved per speaker across speech segments
                for sid, score in scores.items():
                    if score > detected_scores[sid]:
                        detected_scores[sid] = float(score)
            except Exception as e:
                print(f"Voice segment error: {e}")

        # 1. Evaluate full audio utterance
        evaluate_chunk(audio)

        # 2. Evaluate individual speech segments
        try:
            segments = librosa.effects.split(audio, top_db=20)
            for start, end in segments:
                if (end - start) >= sr * 0.4:
                    evaluate_chunk(audio[start:end])
        except Exception as e:
            print(f"Speech split error: {e}")

        return detected_scores

    except Exception as e:
        st.error(f"Voice processing error: {e}")
        return {}