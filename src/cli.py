import argparse


def get_backend(name, reset=False):
    if name == "qdrant":
        from src.qdrant_store import QdrantCollection
        return QdrantCollection(reset=reset)
    from src.store import get_collection
    return get_collection(reset=reset)


def main():
    p = argparse.ArgumentParser(
        prog="python -m src.cli",
        description="Vector ETL pipeline: ingest documents and search them.",
    )
    sub = p.add_subparsers(dest="cmd", required=True)

    ing = sub.add_parser("ingest", help="extract, chunk, embed and load documents")
    ing.add_argument("--path", default="data/raw")
    ing.add_argument("--batch", type=int, default=64)
    ing.add_argument("--threshold", type=float, default=0.45)
    ing.add_argument("--backend", choices=["chroma", "qdrant"], default="chroma")
    ing.add_argument("--reset", action="store_true", help="wipe the collection first")

    s = sub.add_parser("search", help="filtered similarity search")
    s.add_argument("question")
    s.add_argument("--department")
    s.add_argument("--max-tier", type=int)
    s.add_argument("--after", type=int, help="date as YYYYMMDD, e.g. 20240101")
    s.add_argument("-k", type=int, default=5)
    s.add_argument("--backend", choices=["chroma", "qdrant"], default="chroma")

    st = sub.add_parser("stats", help="show how many chunks are stored")
    st.add_argument("--backend", choices=["chroma", "qdrant"], default="chroma")

    args = p.parse_args()

    if args.cmd == "ingest":
        from src.ingest import ingest
        col = get_backend(args.backend, reset=args.reset)
        stats = ingest(root=args.path, batch_size=args.batch,
                       collection=col, threshold=args.threshold)
        print(stats)
        print("Chunks in DB:", col.count())
    elif args.cmd == "search":
        from src.query import search, show
        col = get_backend(args.backend)
        show(search(args.question, department=args.department, max_tier=args.max_tier,
                    after=args.after, k=args.k, collection=col))
    elif args.cmd == "stats":
        print(f"{args.backend}: {get_backend(args.backend).count()} chunks")


if __name__ == "__main__":
    main()