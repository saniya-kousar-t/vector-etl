from sentence_transformers import SentenceTransformer
from src.store import get_collection

MODEL = SentenceTransformer("all-MiniLM-L6-v2")


def build_where(department=None, max_tier=None, after=None):
    conds = []
    if department:
        conds.append({"department": department})
    if max_tier is not None:
        conds.append({"access_tier": {"$lte": max_tier}})
    if after:
        conds.append({"date": {"$gte": after}})      # e.g. 20240101
    if not conds:
        return None
    return conds[0] if len(conds) == 1 else {"$and": conds}


def search(question, department=None, max_tier=None, after=None, k=5, collection=None):
    col = collection if collection is not None else get_collection()
    q = MODEL.encode([question], normalize_embeddings=True).tolist()
    res = col.query(
        query_embeddings=q,
        n_results=k,
        where=build_where(department, max_tier, after),
    )
    return [
        {"text": d, "meta": m, "distance": round(dist, 3)}
        for d, m, dist in zip(res["documents"][0], res["metadatas"][0], res["distances"][0])
    ]


def show(results):
    for r in results:
        m = r["meta"]
        print(f"[{r['distance']}] {m['source']} (dept={m['department']}, tier={m['access_tier']}, date={m['date']})")
        print("   ", r["text"][:140].replace("\n", " "), "\n")