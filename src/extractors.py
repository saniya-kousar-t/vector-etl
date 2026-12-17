from pathlib import Path
import pandas as pd
from pypdf import PdfReader


def extract_pdf(path: Path) -> str:
    reader = PdfReader(path)
    return "\n".join(page.extract_text() or "" for page in reader.pages)


def extract_csv(path: Path) -> str:
    df = pd.read_csv(path, dtype=str).fillna("")
    lines = []
    for _, row in df.iterrows():
        # skip cells that are blank so the text stays clean
        parts = [f"{col}: {str(val).strip()}" for col, val in row.items() if str(val).strip()]
        if parts:
            lines.append(" | ".join(parts))
    return "\n".join(lines)


def extract_text_file(path: Path) -> str:
    return path.read_text(encoding="utf-8", errors="ignore")


def extract(path) -> str:
    path = Path(path)
    ext = path.suffix.lower()
    if ext == ".pdf":
        return extract_pdf(path)
    if ext == ".csv":
        return extract_csv(path)
    if ext in {".md", ".txt"}:
        return extract_text_file(path)
    raise ValueError(f"Unsupported file type: {ext}")