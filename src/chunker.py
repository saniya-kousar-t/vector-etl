import re
import numpy as np


def split_sentences(text: str):
    """Split on sentence endings and newlines, drop empty pieces."""
    parts = re.split(r"(?<=[.!?])\s+|\n+", text)
    return [p.strip() for p in parts if p.strip()]


def fixed_chunks(text: str, size: int = 500):
    """Baseline: cut every `size` characters (used later for comparison)."""
    return [text[i:i + size] for i in range(0, len(text), size)]


def semantic_chunks(text, model, threshold=0.45, max_chars=1000, min_chars=150):
    """
    Walk through sentences. Start a new chunk when the next sentence is
    semantically far from the previous one (similarity < threshold),
    or when the chunk would get too long.
    """
    sents = split_sentences(text)
    if not sents:
        return []

    emb = model.encode(sents, normalize_embeddings=True, batch_size=64)

    chunks, cur, cur_len = [], [sents[0]], len(sents[0])
    for i in range(1, len(sents)):
        sim = float(np.dot(emb[i - 1], emb[i]))  # cosine, since vectors are normalized
        too_long = cur_len + len(sents[i]) > max_chars
        topic_shift = sim < threshold and cur_len >= min_chars
        if too_long or topic_shift:
            chunks.append(" ".join(cur))
            cur, cur_len = [], 0
        cur.append(sents[i])
        cur_len += len(sents[i])
    chunks.append(" ".join(cur))
    return chunks