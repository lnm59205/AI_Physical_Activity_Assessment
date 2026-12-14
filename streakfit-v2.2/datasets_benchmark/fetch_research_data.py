"""Download the pinned public research subset into the local research_data directory."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
from pathlib import Path
import shutil
from urllib.request import urlopen


def sha256(path):
    with path.open("rb") as source:
        return hashlib.file_digest(source, "sha256").hexdigest()


def fetch(entry, root):
    path = (root / entry["path"]).resolve()
    if not path.is_relative_to(root):
        raise ValueError(f"Data path is outside the storage directory: {entry['path']}")
    if path.is_file() and path.stat().st_size == entry["size"] and sha256(path) == entry["sha256"]:
        return path.name
    path.parent.mkdir(parents=True, exist_ok=True)
    incomplete = path.with_suffix(path.suffix + ".part")
    try:
        with urlopen(entry["url"], timeout=45) as request, incomplete.open("wb") as target:
            shutil.copyfileobj(request, target)
        if incomplete.stat().st_size != entry["size"] or sha256(incomplete) != entry["sha256"]:
            raise ValueError(f"Source content does not match the lock file: {entry['url']}")
        incomplete.replace(path)
    finally:
        incomplete.unlink(missing_ok=True)
    return path.name


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--lock", type=Path, default=Path("datasets_benchmark/research_sources.json"))
    ap.add_argument("--output", type=Path, default=Path("research_data"))
    args = ap.parse_args()
    items = json.loads(args.lock.read_text(encoding="utf-8"))["files"]
    with ThreadPoolExecutor(max_workers=4) as pool:
        for result in pool.map(lambda entry: fetch(entry, args.output.resolve()), items):
            print(result)
