"""Extract selected clips from Mendeley Multi-View Fitness v3 using HTTP ranges."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import hashlib
import io
import json
from pathlib import Path
import re
import struct
import time
from urllib.error import URLError
from urllib.request import Request, urlopen
import zipfile
import zlib


SOURCE = "https://data.mendeley.com/datasets/kgbb3yn47p/3"
ARCHIVE = (
    "https://data.mendeley.com/public-files/datasets/kgbb3yn47p/files/"
    "b878bcef-7bbe-4829-9f02-f4e9bb83ed55/file_downloaded"
)
ARCHIVE_SIZE = 3_113_825_556
ARCHIVE_SHA256 = "6f6bfda33f094ba13e8509b1cd9a5c1e479062fd0e7749f6b6713db7d588ef84"
ENTRY = re.compile(
    r"Dataset Subject-wise/(subject_[0-9]+)/(?P<exercise>push_up|squat)/"
    r"(?P<label>good|bad)/(?P<view>front|diagonal|side)/([^/]+\.mp4)"
)
LOCAL_HEADER = struct.Struct("<4s5H3I2H")


def fetch_range(first, last, attempts=5):
    expected = f"bytes {first}-{last}/{ARCHIVE_SIZE}"
    for attempt in range(attempts):
        url = f"{ARCHIVE}?nocache={time.time_ns()}"
        request = Request(url, headers={
            "Range": f"bytes={first}-{last}",
            "Cache-Control": "no-cache",
            "User-Agent": "StreakFit-Research/1.0",
        })
        try:
            with urlopen(request, timeout=90) as response:
                if response.status != 206 or response.headers.get("Content-Range") != expected:
                    raise ValueError(f"Archive server did not return {expected}")
                data = response.read(last - first + 1)
                if len(data) != last - first + 1:
                    raise ValueError(f"Incomplete archive range {expected}")
                return data
        except (URLError, TimeoutError, ValueError, OSError):
            if attempt + 1 == attempts:
                raise
            time.sleep(min(8, 2 * (attempt + 1)))


class ArchiveTail(io.BytesIO):
    def __init__(self, data):
        self.offset = ARCHIVE_SIZE - len(data)
        super().__init__(data)

    def seek(self, offset, whence=io.SEEK_SET):
        return super().seek(offset - self.offset if whence == io.SEEK_SET else offset, whence) + self.offset

    def tell(self):
        return super().tell() + self.offset


def extract(archive_entry, destination):
    if destination.is_file():
        data = destination.read_bytes()
        if len(data) == archive_entry.file_size and zlib.crc32(data) == archive_entry.CRC:
            return hashlib.sha256(data).hexdigest()
    start = archive_entry.header_offset
    end = min(ARCHIVE_SIZE - 1, start + LOCAL_HEADER.size + archive_entry.compress_size + 8191)
    block = fetch_range(start, end)
    signature, *_, name_size, extra_size = LOCAL_HEADER.unpack_from(block)
    if signature != b"PK\x03\x04":
        raise ValueError(f"Invalid local ZIP header for {archive_entry.filename}")
    header_size = LOCAL_HEADER.size + name_size + extra_size
    compressed = block[header_size:header_size + archive_entry.compress_size]
    if len(compressed) != archive_entry.compress_size:
        compressed = fetch_range(start + header_size, start + header_size + archive_entry.compress_size - 1)
    if archive_entry.compress_type == zipfile.ZIP_DEFLATED:
        data = zlib.decompress(compressed, wbits=-15)
    elif archive_entry.compress_type == zipfile.ZIP_STORED:
        data = compressed
    else:
        raise ValueError(f"Unsupported ZIP compression {archive_entry.compress_type}")
    if len(data) != archive_entry.file_size or zlib.crc32(data) != archive_entry.CRC:
        raise ValueError(f"ZIP checksum mismatch for {archive_entry.filename}")
    partial = destination.with_suffix(".part")
    partial.write_bytes(data)
    partial.replace(destination)
    return hashlib.sha256(data).hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=Path("research_data/core_training"))
    parser.add_argument("--view", action="append", choices=("front", "side", "diagonal"))
    parser.add_argument("--exercise", action="append", choices=("pushup", "squat"))
    parser.add_argument("--workers", type=int, default=6)
    args = parser.parse_args()
    if args.workers < 1:
        parser.error("--workers must be positive")
    views = set(args.view or ("side",))
    exercises = set(args.exercise or ("pushup", "squat"))
    media = args.output / "mendeley_v3"
    media.mkdir(parents=True, exist_ok=True)
    tail = args.output / "mendeley_range.bin"
    if not tail.is_file():
        tail.write_bytes(fetch_range(ARCHIVE_SIZE - 2_097_152, ARCHIVE_SIZE - 1))
    jobs = []
    with zipfile.ZipFile(ArchiveTail(tail.read_bytes())) as archive:
        for entry in archive.infolist():
            match = ENTRY.fullmatch(entry.filename)
            if not match:
                continue
            participant, exercise, label, view, name = match.groups()
            exercise = "pushup" if exercise == "push_up" else exercise
            if exercise in exercises and view in views:
                file = f"{participant}_{exercise}_{label}_{view}.mp4"
                jobs.append((entry, media / file, {
                    "id": "mendeley_" + Path(file).stem, "file": f"{media.name}/{file}",
                    "exercise": exercise, "participant": participant, "view": view, "source": "MendeleyFitnessV3",
                    "expected_form_correct": label == "good", "archive_member": entry.filename,
                }))
    if not jobs:
        raise ValueError("No matching source clips")

    def download(job):
        entry, file, clip = job
        sha256 = extract(entry, file)
        print(clip["id"], entry.file_size, flush=True)
        return {**clip, "sha256": sha256, "size": entry.file_size}

    with ThreadPoolExecutor(max_workers=args.workers) as pool:
        clips = list(pool.map(download, jobs))
    manifest = {
        "source": SOURCE, "license": "CC BY 4.0", "archive_size": ARCHIVE_SIZE,
        "archive_sha256_provider_metadata": ARCHIVE_SHA256, "clips": clips,
    }
    path = args.output / "mendeley_manifest.json"
    path.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    print(f"{len(clips)} verified videos: {path}")


if __name__ == "__main__":
    main()
