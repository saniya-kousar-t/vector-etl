# Vector ETL Pipeline
**Full project report:** [docs/PROJECT_REPORT.pdf](docs/PROJECT_REPORT.pdf)

An automated pipeline that extracts messy, multi-format client documents (PDF, CSV,
Markdown), splits them into semantic chunks, preserves metadata (department, access
tier, date), and indexes them into a vector database (ChromaDB or Qdrant) with a
cosine similarity index. It supports metadata-filtered search as an access-control
demo, and includes a CLI, a FastAPI endpoint, batch-ingestion benchmarks and
chunking-strategy evaluations.

## Features

- **Multi-format extraction:** PDF (`pypdf`), CSV (`pandas`), Markdown/text
- **Semantic chunking** that splits where the topic changes, plus a fixed-size baseline
- **Metadata on every chunk:** `source`, `department`, `access_tier`, `date`, `file_type`
- **Two backends:** ChromaDB (default) and Qdrant local mode, with the same
  `upsert / count / query` interface
- **Batched, idempotent ingestion:** re-running never creates duplicates
- **Metadata-filtered search:** a tier-1 user can never retrieve tier-3 documents
- **CLI and REST API** (FastAPI)
- **Benchmarks and evaluations:** batch size, backend comparison, chunking strategies
- **Tests:** pytest suite

## Architecture

```
files (PDF / CSV / MD)
   -> extract text
   -> semantic chunking + metadata
   -> embeddings (all-MiniLM-L6-v2, 384 dimensions)
   -> ChromaDB or Qdrant (cosine)
   -> filtered similarity search
   -> CLI / API / benchmarks
```

## Project structure

```
.
├── data/
│   ├── raw/{hr,finance,engineering}/   # generated sample documents (21 files)
│   ├── long_raw/                       # generated long documents for evaluation
│   └── manifest.yaml                   # department, access tier, date per file
├── notebooks/01_pipeline.ipynb         # driver notebook
├── src/
│   ├── extractors.py                   # format-specific text extraction
│   ├── chunker.py                      # semantic chunking + fixed-size baseline
│   ├── metadata.py                     # manifest-driven metadata with fallbacks
│   ├── store.py                        # ChromaDB collection (cosine index)
│   ├── qdrant_store.py                 # Qdrant backend, same interface
│   ├── ingest.py                       # batched, idempotent ingestion
│   ├── query.py                        # similarity search with metadata filters
│   ├── benchmark.py                    # ingestion and query benchmarks
│   ├── evaluate.py                     # chunking evaluation (short corpus)
│   ├── long_eval.py                    # chunking evaluation (long documents)
│   ├── cli.py                          # command line interface
│   └── api.py                          # FastAPI search endpoint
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

### Command line

```bash
python -m src.cli ingest --reset                      # load into ChromaDB
python -m src.cli ingest --backend qdrant --reset     # load into Qdrant
python -m src.cli stats
python -m src.cli search "how many vacation days do I get?" --department hr --max-tier 2 -k 3
python -m src.cli search "salary range for engineers" --max-tier 1 -k 3
```

Filters: `--department`, `--max-tier`, `--after YYYYMMDD`, `-k`, `--backend`.

Qdrant local mode allows only one process to open its folder at a time, so close any
notebook using it before running the CLI.

### REST API

```bash
python -m uvicorn src.api:app --reload
```

- `GET /health` returns `{"status":"ok","chunks":45}`
- `GET /search?q=vacation days&department=hr&max_tier=2&k=3`
- Interactive docs at `http://127.0.0.1:8000/docs`

### Python

```python
from src.store import get_collection
from src.ingest import ingest
from src.query import search, show

col = get_collection(reset=True)
print(ingest(collection=col))   # {'files': 21, 'chunks': 45, 'skipped': 0, ...}

show(search("what is the salary range for engineers?", max_tier=1, collection=col))
```

### Tests

```bash
python -m pytest -v
```

## How it works

**Extraction.** One reader per format. CSV rows become readable lines with blank cells
dropped. Files that fail to read are skipped and counted, so one bad file never stops
a run.

**Semantic chunking.** Sentences are embedded, and a new chunk starts when the cosine
similarity between adjacent sentences falls below a threshold (default 0.45), subject
to minimum and maximum chunk sizes. A fixed-size baseline cut the word "Maternity"
into `Matern|ity`; semantic chunks end on sentence boundaries.

**Metadata.** Each chunk inherits its file's metadata from `manifest.yaml`, with
fallbacks (folder name, modified date, lowest tier). Dates are stored as integers
(for example 20240220) so range filters work.

**Idempotent ingestion.** Chunk IDs are content hashes and writes use `upsert`, so
re-running does not duplicate data (45 chunks after the first run and after the second).

**Access control.** Filters are applied inside the vector query. For a salary question,
an unfiltered search returned `hr/salary_bands.md` (tier 3) first. With `max_tier=1`
it was excluded, and only tier-1 documents came back. This was verified through the
Python API, the CLI, the REST API and the Qdrant backend.

## Benchmark: ingestion

Dataset: 420 files (21 sample files x 20 copies), 900 chunks, CPU only. Run once in
ascending batch-size order and once in descending order.

| Batch size | Ascending run (s) | Chunks/sec | Descending run (s) | Chunks/sec |
|---|---|---|---|---|
| 16 | 38.91 | 23.1 | 31.61 | 28.5 |
| 64 | 44.22 | 20.4 | 38.83 | 23.2 |
| 128 | 48.06 | 18.7 | 43.03 | 20.9 |
| 256 | 49.85 | 18.1 | 55.62 | 16.2 |

Query latency (top-5, 50 queries, 900 chunks): **p50 12.3 ms, p95 16.8 ms**.

**Finding:** batch size 16 was fastest in both orders, so the effect is not laptop heat.
Likely cause: end-to-end time is dominated by sentence-level embedding inside the
semantic chunker (which uses its own fixed internal batch size), and larger batches give
no benefit on a CPU. Absolute timings vary by several seconds between runs, so only the
ranking is reliable.

## Backend comparison: ChromaDB vs Qdrant

`QdrantCollection` (`src/qdrant_store.py`) exposes the same `upsert`, `count` and
`query` methods as the Chroma collection and translates the metadata filters into
Qdrant filters. Ingestion is idempotent on both (45 chunks), and the tier-1
access-control check passes on both.

Database-only comparison: 900 pre-embedded chunks (batch 64), then 50 top-5 queries.

| Backend | Load seconds | p50 ms | p95 ms |
|---|---|---|---|
| ChromaDB | 1.8 | 14.6 | 22.2 |
| Qdrant (local mode) | 9.0 | 13.9 | 18.3 |

**Finding:** ChromaDB loaded about 5x faster. Query latency was similar, and much of it
is the shared cost of embedding the question. Qdrant local mode is a development
implementation, so this does not predict server-mode performance. Single run.

## Chunking evaluation

### Short corpus (21 files, 10 questions)

`answer@1` is the share of questions where the top-1 chunk contains the answer text.
Every method found the right file for all 10 questions.

| Method | Chunks | Avg chars | answer@1 |
|---|---|---|---|
| semantic (0.45) | 45 | 253 | 0.9 |
| fixed 300 | 47 | 243 | 1.0 |
| fixed 150 | 85 | 134 | 1.0 |
| fixed 100 | 124 | 92 | 0.9 |

Semantic threshold sweep: 0.35 -> 1.0, 0.45 -> 0.9, 0.55 -> 0.9, 0.65 -> 0.9.
Semantic chunking reached 1.0 at top-3 and top-5. The one top-1 miss ("What uptime
does the vendor guarantee?") returned the right file but a neighbouring chunk.

### Long documents (3 files, 18 sections, 18 questions, 5,966 characters)

| Method | Chunks | Avg chars | answer@1 | answer@3 |
|---|---|---|---|---|
| semantic 0.35 | 30 | 197 | 0.83 | 0.94 |
| semantic 0.45 | 33 | 179 | 0.78 | 0.94 |
| semantic 0.55 | 34 | 174 | 0.89 | 0.94 |
| fixed 300 | 21 | 284 | 0.61 | 0.89 |
| fixed 500 | 13 | 459 | 0.94 | 0.94 |
| fixed 1000 | 7 | 852 | 0.83 | 0.94 |

**Findings:**
- There is no evidence that semantic chunking beats a well-sized fixed split. Fixed 500
  had the best top-1 score (17 of 18), probably because its size is close to the length
  of one section in this corpus.
- Fixed 300 was clearly worst (11 of 18). Semantic chunking beat it by 3 to 5
  questions, so its advantage here is robustness: it does not depend on picking a
  good size, and it never cuts mid-word.
- At top-3 all methods except fixed 300 tie at 0.94.
- The best threshold is not stable: 0.35 looked best on the short corpus, 0.55 on the
  long one.
- The top-1 metric favours larger chunks, which handicaps semantic chunks (about 180
  characters on average).

## Limitations

- The data is synthetic and small, so results show the pipeline works, not how it scales.
- The long evaluation corpus was written by the author, and one question is about
  5.6 points, so differences of one or two questions are not conclusive.
- Access control is a metadata filter at query time. A production system also needs
  authentication and a per-user tier lookup.
- Timings come from single runs on one laptop CPU.
- Qdrant was tested only in local mode.

## Future work

- Qdrant server mode (Docker) compared with local mode
- A larger, independent corpus and a retrieval metric that does not depend on chunk length
- Reranking and hybrid keyword + vector search
- Docker image and API authentication
- Repeated benchmark runs with confidence intervals
