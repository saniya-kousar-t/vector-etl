# Vector ETL Pipeline

Automated ingestion pipeline that extracts messy multi-format client documents
(PDF, CSV, Markdown), chunks them semantically, preserves metadata, and indexes
them into ChromaDB with a cosine similarity index. Supports metadata-filtered
search (department, access tier, date) and batch-ingestion benchmarking.

## Architecture

```
files (PDF/CSV/MD) -> extract text -> semantic chunking + metadata
        -> embeddings (all-MiniLM-L6-v2) -> ChromaDB (cosine, HNSW)
        -> filtered search -> benchmark
```

| Module | Role |
|---|---|
| `src/extractors.py` | Format-specific text extraction |
| `src/chunker.py` | Semantic chunking (plus fixed-size baseline) |
| `src/metadata.py` | Manifest-driven metadata with fallbacks |
| `src/store.py` | ChromaDB collection with cosine index |
| `src/ingest.py` | Batched, idempotent ingestion |
| `src/query.py` | Similarity search with metadata filters |
| `src/benchmark.py` | Ingestion and query benchmarks |

## Setup

```bash
python -m venv .venv
.venv\Scripts\activate        # Mac/Linux: source .venv/bin/activate
pip install -r requirements.txt
python generate_data.py       # creates 21 sample documents + manifest
```

## Usage

```python
from src.store import get_collection
from src.ingest import ingest
from src.query import search, show

col = get_collection(reset=True)
print(ingest(collection=col))

# a tier-1 user can never retrieve tier-3 documents
show(search("what is the salary range?", max_tier=1, collection=col))
```

Run the tests with `python -m pytest -v`.

## How it works

**Semantic chunking.** Sentences are embedded, and a new chunk starts when the
cosine similarity between adjacent sentences falls below a threshold (0.45),
with a minimum and maximum chunk size. Fixed-size chunking cut words in half
(`Matern|ity`), while semantic chunks end on sentence boundaries.

**Metadata.** Every chunk carries `source`, `department`, `access_tier`, `date`
and `file_type`. Dates are stored as integers (20240220) so range filters work.

**Idempotent ingestion.** Chunk IDs are content hashes and writes use `upsert`,
so re-running never duplicates data (45 chunks after one run and after two).

**Access control.** Filtering happens inside the vector query. A tier-1 query
for salary data returned only tier-1 documents, and `salary_bands.md` (tier 3)
disappeared from the results.

## Benchmark

Dataset: 420 files (21 sample files x 20 copies), 900 chunks, CPU only.

| Batch size | Seconds | Chunks/sec |
|---|---|---|
| 16 | 38.91 | 23.1 |
| 64 | 44.22 | 20.4 |
| 128 | 48.06 | 18.7 |
| 256 | 49.85 | 18.1 |

Query latency (top-5, 50 queries): p50 12.3 ms, p95 16.8 ms.

**Finding:** smaller batches were fastest on CPU. End-to-end throughput is
dominated by sentence-level embedding inside the semantic chunker, not by
database writes.

## Future work

- Qdrant backend behind a common store interface
- Retrieval-quality evaluation: semantic vs fixed-size chunking
- Reranking and a FastAPI `/search` endpoint