import yaml
from datetime import datetime
from pathlib import Path


def load_manifest(path="data/manifest.yaml") -> dict:
    p = Path(path)
    if not p.exists():
        return {}
    with open(p, encoding="utf-8") as f:
        return yaml.safe_load(f) or {}


def get_metadata(file, root, manifest: dict) -> dict:
    file, root = Path(file), Path(root)
    rel = file.relative_to(root).as_posix()      # e.g. "hr/leave_policy.md"
    m = manifest.get(rel, {})

    # fallbacks if the file is missing from the manifest
    date = str(m.get("date", datetime.fromtimestamp(file.stat().st_mtime).date()))
    return {
        "source": rel,
        "department": m.get("department", file.parent.name),
        "access_tier": int(m.get("access_tier", 1)),
        "date": int(date.replace("-", "")),      # 2024-02-20 -> 20240220, so range filters work
        "file_type": file.suffix.lstrip("."),
    }