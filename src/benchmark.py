import json
import shutil
import statistics
import time
from pathlib import Path

import chromadb

from src.ingest import ingest
from src.query import search


def make_big_dataset(src="data/raw", dst="data/bench_raw", copies=20):
    """Duplicate the sample files N times so timings are meaningful."""
    src, dst = Path(src), Path(dst)
    if dst.exists():
        shutil.rmtree(dst)
    for n in range(copies):
        for f in src.rglob("*"):
            if f.is_file():
                target = dst / f.relative_to(src).parent / f"{f.stem}_copy{n}{f.suffix}"
                target.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy(f, target)
    return dst


def bench_ingest(root, batch_sizes=(16, 64, 128, 256)):
    client = chromadb.PersistentClient(path="chroma_db")
    results = []
    for bs in batch_sizes:
        try:
            client.delete_collection("bench")
        except Exception:
            pass
        col = client.create_collection("bench", metadata={"hnsw:space": "cosine"})
        stats = ingest(root=root, batch_size=bs, collection=col)
        results.append({"batch_size": bs, **stats})
    return results, col


def bench_query(col, n=50):
    questions = [
        "expense reimbursement policy",
        "how many vacation days do I get?",
        "what to do during a production incident?",
        "password requirements",
    ]
    lat = []
    for i in range(n):
        t = time.perf_counter()
        search(questions[i % len(questions)], k=5, collection=col)
        lat.append((time.perf_counter() - t) * 1000)
    lat.sort()
    return {
        "p50_ms": round(statistics.median(lat), 1),
        "p95_ms": round(lat[int(len(lat) * 0.95) - 1], 1),
        "queries": n,
    }