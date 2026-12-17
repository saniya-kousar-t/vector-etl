# Vector ETL Pipeline

An automated pipeline that extracts messy, multi-format client documents (PDF, CSV,
Markdown), splits them into semantic chunks, preserves metadata (department, access
tier, date), and indexes them into ChromaDB with a cosine similarity index.
It supports metadata-filtered search (a simple access-control demo) and includes
batch-ingestion benchmarks and a chunking-strategy evaluation.

## Features

- **Multi-format extraction:** PDF (`pypdf`), CSV (`pandas`) and Markdown/text
- **Semantic chunking:** splits where the topic changes, not at a fixed character count
- **Metadata preservation:** every chunk keeps `source`, `department`, `access_tier`, `date`, `file_type`
- **ChromaDB with a cosine (HNSW) index**, persisted to disk
- **Batched, idempotent ingestion:** re-running never creates duplicates
- **Metadata-filtered search:** a tier-1 user can never retrieve tier-3 documents
- **Benchmarks:** ingestion speed by batch size, and query latency
- **Tests and evaluation:** pytest suite and a semantic vs fixed chunking comparison

## Architecture

```
files (PDF / CSV / MD)
   -> extract text
   -> semantic chunking + metadata
   -> embeddings (all-MiniLM-L6-v2, 384 dimensions)
   -> ChromaDB (cosine, HNSW)
   -> filtered similarity search
   -> benchmark / evaluation
```

## Project structure

```
.
├── data/
│   ├── raw/{hr,finance,engineering}/   # generated sample documents
│   └── manifest.yaml                   # department, access tier, date per file
├── notebooks/01_pipeline.ipynb         # driver notebook
├── src/
│   ├── extractors.py                   # format-specific text extraction
│   ├── chunker.py                      # semantic chunking + fixed-size baseline
│   ├── metadata.py                     # manifest-driven metadata with fallbacks
│   ├── store.py                        # ChromaDB collection with cosine index
│   ├── ingest.py                       # batched, idempotent ingestion
│   ├── query.py                        # similarity search with metadata filters
│   ├── benchmark.py                    # ingestion and query benchmarks
│   └── evaluate.py                     # chunking strategy evaluation
├── tests/test_pipeline.py
├── generate_data.py                    # creates the sample dataset
├── requirements.txt
└── README.md
```

## Setup

```bash
python -m venv .venv
.venv\Scripts\activate          # Mac/Linux: source .venv/bin/activate
pip install -r requirements.txt
python generate_data.py         # creates 21 sample files + manifest
```

The first run downloads the embedding model (about 90 MB), so it needs internet once.
No GPU is required.

## Usage

```python
from src.store import get_collection
from src.ingest import ingest
from src.query import search, show

col = get_collection(reset=True)
print(ingest(collection=col))
# {'files': 21, 'chunks': 45, 'skipped': 0, ...}

# no filter
show(search("what is the salary range for engineers?", k=3, collection=col))

# a tier-1 user cannot retrieve tier-2 or tier-3 documents
show(search("what is the salary range for engineers?", max_tier=1, k=3, collection=col))

# combine filters: department, maximum tier, and date (YYYYMMDD)
show(search("which vendor invoices are overdue?",
            department="finance", after=20240101, k=3, collection=col))
```

Run the tests:

```bash
python -m pytest -v
```

## How it works

**Extraction.** Each format has its own reader. CSV rows become readable lines such as
`invoice_id: INV-2000 | vendor: BlueSky | amount: 12000`, and blank cells are dropped.
Files that fail to read are skipped and counted, so one bad file never stops a run.

**Semantic chunking.** Sentences are embedded, and a new chunk starts when the cosine
similarity between adjacent sentences falls below a threshold (0.45), subject to
minimum and maximum chunk sizes. A fixed-size baseline cut the word "Maternity" into
`Matern|ity`, while semantic chunks end on sentence boundaries.

**Metadata.** Each chunk inherits its file's metadata from `manifest.yaml`, with
fallbacks (folder name, modified date, lowest tier) for files missing from it. Dates are
stored as integers (e.g. 20240220) so ChromaDB range filters work.

**Idempotent ingestion.** Chunk IDs are content hashes and writes use `upsert`, so
re-running does not duplicate data (45 chunks after the first run and after the second).

**Access control.** Filters are applied inside the vector query. For a salary question,
an unfiltered search returned `hr/salary_bands.md` (tier 3) first. With `max_tier=1`
it was excluded, and only tier-1 documents came back.

## Benchmark

Dataset: 420 files (21 sample files x 20 copies), 900 chunks, CPU only.

| Batch size | Seconds | Chunks/sec |
|---|---|---|
| 16 | 38.91 | 23.1 |
| 64 | 44.22 | 20.4 |
| 128 | 48.06 | 18.7 |
| 256 | 49.85 | 18.1 |

Query latency (top-5, 50 queries, 900 chunks): **p50 12.3 ms, p95 16.8 ms**.

**Finding:** smaller batches were fastest on CPU, in both ascending and descending
run order (batch 16 was fastest first and last), so the effect is not laptop heat.
Likely cause: end-to-end time is dominated by sentence-level embedding inside the
semantic chunker (fixed internal batch size), and larger batches give no CPU benefit.
Absolute timings vary by a few seconds between runs, so only the ranking is reliable.

Reverse-order run (256 -> 16): 55.62 s, 43.03 s, 38.83 s, 31.61 s.

## Chunking evaluation

10 questions with known answers, scored by whether the top-1 retrieved chunk contains
the answer text (`answer@1`). Same embedding model and index for every run.

| Method | Chunks | Avg chars | answer@1 |
|---|---|---|---|
| semantic (threshold 0.45) | 45 | 253 | 0.9 |
| fixed 300 | 47 | 243 | 1.0 |
| fixed 150 | 85 | 134 | 1.0 |
| fixed 100 | 124 | 92 | 0.9 |

Semantic chunking at higher k: answer@3 = 1.0, answer@5 = 1.0.

### Threshold sweep (semantic chunking)

| Threshold | Chunks | Avg chars | answer@1 |
|---|---|---|---|
| 0.35 | 43 | 264 | 1.0 |
| 0.45 | 45 | 253 | 0.9 |
| 0.55 | 46 | 247 | 0.9 |
| 0.65 | 47 | 243 | 0.9 |

**Finding:** no measurable advantage for semantic chunking on this corpus. The one
semantic miss at top-1 ("What uptime does the vendor guarantee?") returned the correct
file but a neighbouring chunk, because the opening chunk shares the word "vendor" with
the question. The answer chunk was retrieved at top-3. A lower threshold (0.35, fewer
splits) fixed that miss, but with 10 questions this is a single-question difference, so
it is a hint, not proof. Documents are short (about 500 characters), so testing on long
documents with a larger question set is the next step.

## Limitations

- The sample data is synthetic and small (21 files), so results show the pipeline works,
  not how it scales.
- Access control is enforced by metadata filters at query time. A production system
  would also need authentication and per-user tier lookup.
- The chunking evaluation is too small to rank methods.

## Future work

- Qdrant backend behind a common store interface, compared in the benchmark
- Chunking evaluation on long documents with a larger question set
- Reranking and a FastAPI `/search` endpoint
- CLI entry point and Docker image

