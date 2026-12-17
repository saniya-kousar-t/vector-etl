from typing import Optional

from fastapi import FastAPI, Query
from pydantic import BaseModel

from src.store import get_collection
from src.query import search

app = FastAPI(title="Vector ETL Search API")
col = get_collection()


class Hit(BaseModel):
    source: str
    department: str
    access_tier: int
    date: int
    distance: float
    text: str


@app.get("/health")
def health():
    return {"status": "ok", "chunks": col.count()}


@app.get("/search", response_model=list[Hit])
def search_endpoint(
    q: str = Query(..., min_length=1, description="the question"),
    department: Optional[str] = None,
    max_tier: Optional[int] = Query(None, ge=1),
    after: Optional[int] = Query(None, description="date as YYYYMMDD"),
    k: int = Query(5, ge=1, le=20),
):
    results = search(q, department=department, max_tier=max_tier,
                     after=after, k=k, collection=col)
    return [
        Hit(source=r["meta"]["source"], department=r["meta"]["department"],
            access_tier=r["meta"]["access_tier"], date=r["meta"]["date"],
            distance=r["distance"], text=r["text"])
        for r in results
    ]