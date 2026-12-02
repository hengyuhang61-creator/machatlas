"""Read pinned inputs and write portable analysis artifacts."""
import csv
import hashlib
import json
from pathlib import Path
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_INPUTS = ROOT / "sources/local/inputs"

def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()

def json_write(path, record):
    path.write_text(json.dumps(record, indent=2, allow_nan=False) + "\n", encoding="utf-8")

def csv_write(path, rows):
    with path.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)

def read_csv(path, columns):
    with path.open(encoding="utf-8-sig", newline="") as stream:
        reader = csv.DictReader(stream)
        missing = set(columns) - set(reader.fieldnames or [])
        if missing:
            raise ValueError(f"{path.name}: missing columns with declared units: {sorted(missing)}")
        yield from reader

def lock():
    return json.loads((ROOT / "sources/inputs.json").read_text(encoding="utf-8"))

def verify(path, record):
    if not path.is_file():
        raise FileNotFoundError(f"Missing pinned input {path}; run the fetch command first")
    if path.stat().st_size != record["bytes"] or digest(path) != record["sha256"]:
        raise ValueError(f"{path.name}: SHA-256/size mismatch; check case, units, and model identity")

def case_inputs(case, cache, fetch=False):
    directory = cache / case
    records = lock()[case]
    if fetch:
        directory.mkdir(parents=True, exist_ok=True)
    for name, record in records.items():
        path = directory / name
        if fetch and not path.exists():
            partial = path.with_suffix(path.suffix + ".part")
            request = Request(record["url"], headers={"User-Agent": "SWBLI-Physics-Bench/0.1"})
            with urlopen(request, timeout=40) as response, partial.open("wb") as stream:
                remaining = record["bytes"]
                while chunk := response.read(min(1024**2, remaining + 1)):
                    remaining -= len(chunk)
                    if remaining < 0:
                        raise ValueError(f"{name}: download exceeds pinned size")
                    stream.write(chunk)
            verify(partial, record)
            partial.replace(path)
        verify(path, record)
    return directory, records

