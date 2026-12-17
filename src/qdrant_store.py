import uuid

from qdrant_client import QdrantClient
from qdrant_client.models import (
    Distance, VectorParams, PointStruct,
    Filter, FieldCondition, MatchValue, Range,
)

_clients = {}

import atexit

@atexit.register
def _close_all():
    for c in _clients.values():
        try:
            c.close()
        except Exception:
            pass   # local mode allows only one client per folder, so reuse it


def _client(path):
    if path not in _clients:
        _clients[path] = QdrantClient(path=path)
    return _clients[path]


def _to_uuid(hex_id: str) -> str:
    """Qdrant ids must be ints or UUIDs, so turn our sha1 hash into a UUID."""
    return str(uuid.UUID(hex=hex_id[:32]))


def _condition(key, val):
    if isinstance(val, dict):                      # e.g. {"$lte": 2}
        op, v = next(iter(val.items()))
        name = {"$lte": "lte", "$gte": "gte", "$lt": "lt", "$gt": "gt"}[op]
        return FieldCondition(key=key, range=Range(**{name: v}))
    return FieldCondition(key=key, match=MatchValue(value=val))


def _to_filter(where):
    """Translate the Chroma-style filter from build_where() into a Qdrant filter."""
    if not where:
        return None
    items = where["$and"] if "$and" in where else [where]
    must = [_condition(k, v) for item in items for k, v in item.items()]
    return Filter(must=must)


class QdrantCollection:
    def __init__(self, path="qdrant_db", name="client_docs", reset=False, dim=384):
        self.client = _client(path)
        self.name = name
        if reset and self.client.collection_exists(name):
            self.client.delete_collection(name)
        if not self.client.collection_exists(name):
            self.client.create_collection(
                name, vectors_config=VectorParams(size=dim, distance=Distance.COSINE)
            )

    def upsert(self, ids, documents, embeddings, metadatas):
        points = [
            PointStruct(id=_to_uuid(i), vector=list(map(float, e)), payload={**m, "text": d})
            for i, d, e, m in zip(ids, documents, embeddings, metadatas)
        ]
        self.client.upsert(self.name, points=points)

    def count(self):
        return self.client.count(self.name, exact=True).count

    def query(self, query_embeddings, n_results=5, where=None):
        pts = self.client.query_points(
            self.name,
            query=query_embeddings[0],
            limit=n_results,
            query_filter=_to_filter(where),
            with_payload=True,
        ).points
        docs, metas, dists = [], [], []
        for p in pts:
            payload = dict(p.payload)
            docs.append(payload.pop("text"))
            metas.append(payload)
            dists.append(1 - p.score)      # Qdrant gives similarity; Chroma gives distance
        return {"documents": [docs], "metadatas": [metas], "distances": [dists]}