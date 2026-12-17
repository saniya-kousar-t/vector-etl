## Benchmark
Dataset: 420 files (21 sample files x 20 copies), 900 chunks, CPU only.

| Batch size | Seconds | Chunks/sec |
|---|---|---|
| 16 | 38.91 | 23.1 |
| 64 | 44.22 | 20.4 |
| 128 | 48.06 | 18.7 |
| 256 | 49.85 | 18.1 |

Query latency (top-5, 50 queries): p50 12.3 ms, p95 16.8 ms.

**Finding:** smaller batches were fastest on CPU. End-to-end throughput is dominated by
sentence-level embedding inside the semantic chunker, not by database writes.