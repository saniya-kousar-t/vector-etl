import hashlib
import time
from pathlib import Path

from sentence_transformers import SentenceTransformer
from tqdm import tqdm

from src.extractors import extract
from src.chunker import semantic_chunks
from src.metadata import load_manifest, get_metadata
from src.store import get_collection

MODEL = SentenceTransformer("all-MiniLM-L6-v2")


def ingest(root="data/raw", batch_size=64, collection=None, threshold=0.45):
    root = Path(root)
    col = collection if collection is not None else get_collection()
    manifest = load_manifest()

    ids, docs, metas = [], [], []
    stats = {"files": 0, "chunks": 0, "skipped": 0}
    start = time.perf_counter()

    def flush():
        if not ids:
            return
        embs = MODEL.encode(docs, normalize_embeddings=True, batch_size=batch_size).tolist()
        col.upsert(ids=ids, documents=docs, embeddings=embs, metadatas=metas)
        ids.clear(); docs.clear(); metas.clear()

    files = sorted(p for p in root.rglob("*") if p.is_file())
    for f in tqdm(files, desc="Ingesting"):
        try:
            text = extract(f)
        except Exception as e:
            print(f"skip {f}: {e}")
            stats["skipped"] += 1
            continue

        meta = get_metadata(f, root, manifest)
        for i, chunk in enumerate(semantic_chunks(text, MODEL, threshold=threshold)):
            # hash-based id -> re-running never creates duplicates (idempotent)
            cid = hashlib.sha1(f"{meta['source']}:{i}:{chunk}".encode()).hexdigest()
            ids.append(cid)
            docs.append(chunk)
            metas.append({**meta, "chunk_index": i})
            stats["chunks"] += 1
            if len(ids) >= batch_size:
                flush()
        stats["files"] += 1

    flush()

    stats["seconds"] = round(time.perf_counter() - start, 2)
    stats["chunks_per_sec"] = round(stats["chunks"] / max(stats["seconds"], 0.01), 1)
    return stats


if __name__ == "__main__":
    print(ingest())