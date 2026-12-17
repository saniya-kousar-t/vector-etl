import hashlib
from pathlib import Path

from src.extractors import extract
from src.chunker import semantic_chunks, fixed_chunks
from src.metadata import load_manifest, get_metadata
from src.store import get_collection
from src.ingest import MODEL
from src.query import search

# (question, file that contains the answer)
QUESTIONS = [
    ("How many days of casual leave do employees get?", "hr/leave_policy.md"),
    ("How long is maternity leave?", "hr/leave_policy.md"),
    ("How much is the home office stipend?", "hr/remote_work.md"),
    ("How many dependents does health insurance cover?", "hr/employee_handbook.pdf"),
    ("What is the daily meal allowance when traveling?", "finance/expense_policy.md"),
    ("Who must sign off on expenses above 100000?", "finance/expense_policy.md"),
    ("What uptime does the vendor guarantee?", "finance/vendor_contract.pdf"),
    ("How fast must the on-call engineer acknowledge an alert?", "engineering/incident_runbook.md"),
    ("What is the minimum password length?", "engineering/security_policy.pdf"),
    ("Can we deploy to production on Fridays?", "engineering/deployment_guide.pdf"),
]


def build(name, chunk_fn, root="data/raw"):
    """Chunk every file with chunk_fn and load it into its own collection."""
    root = Path(root)
    col = get_collection(name=name, reset=True)
    manifest = load_manifest()
    ids, docs, metas = [], [], []
    for f in sorted(p for p in root.rglob("*") if p.is_file()):
        meta = get_metadata(f, root, manifest)
        chunks = [c.strip() for c in chunk_fn(extract(f)) if c.strip()]
        for i, chunk in enumerate(chunks):
            ids.append(hashlib.sha1(f"{meta['source']}:{i}:{chunk}".encode()).hexdigest())
            docs.append(chunk)
            metas.append({**meta, "chunk_index": i})
    embs = MODEL.encode(docs, normalize_embeddings=True, batch_size=64).tolist()
    col.upsert(ids=ids, documents=docs, embeddings=embs, metadatas=metas)
    avg_len = round(sum(len(d) for d in docs) / len(docs))
    return col, {"chunks": len(docs), "avg_chars": avg_len}


def evaluate(col, ks=(1, 3)):
    hits = {k: 0 for k in ks}
    misses = []
    for question, expected in QUESTIONS:
        res = search(question, k=max(ks), collection=col)
        sources = [r["meta"]["source"] for r in res]
        for k in ks:
            if expected in sources[:k]:
                hits[k] += 1
        if expected not in sources[:max(ks)]:
            misses.append((question, expected, sources))
    n = len(QUESTIONS)
    return {f"hit@{k}": round(hits[k] / n, 2) for k in ks}, misses


def compare(fixed_size=300, semantic_threshold=0.45):
    rows, all_misses = [], {}
    methods = {
        "semantic": lambda t: semantic_chunks(t, MODEL, threshold=semantic_threshold),
        "fixed": lambda t: fixed_chunks(t, fixed_size),
    }
    for name, fn in methods.items():
        col, info = build(f"eval_{name}", fn)
        scores, misses = evaluate(col)
        rows.append({"method": name, **info, **scores})
        all_misses[name] = misses
    return rows, all_misses

import re

# (question index) -> text that must appear in the top-k chunks
ANSWERS = ["18 days", "26 weeks", "15000", "4 dependents", "1200",
           "CFO", "99.9", "5 minutes", "12 characters", "Fridays"]


def evaluate_answers(col, k=1):
    """Stricter: does the retrieved chunk itself contain the answer text?"""
    hits, misses = 0, []
    for (question, _), answer in zip(QUESTIONS, ANSWERS):
        res = search(question, k=k, collection=col)
        text = re.sub(r"\s+", " ", " ".join(r["text"] for r in res))
        if answer in text:
            hits += 1
        else:
            misses.append((question, answer))
    return round(hits / len(QUESTIONS), 2), misses


def compare_strict(fixed_size=300, semantic_threshold=0.45, k=1):
    rows = []
    methods = {
        "semantic": lambda t: semantic_chunks(t, MODEL, threshold=semantic_threshold),
        f"fixed_{fixed_size}": lambda t: fixed_chunks(t, fixed_size),
    }
    for name, fn in methods.items():
        col, info = build(f"eval_{name}", fn)
        score, misses = evaluate_answers(col, k=k)
        rows.append({"method": name, **info, f"answer@{k}": score, "misses": len(misses)})
    return rows