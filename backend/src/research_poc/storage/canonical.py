"""Build immutable monthly 1m datasets with verified logical identity."""

import argparse
from dataclasses import fields
from datetime import datetime, timedelta, timezone
import hashlib
import json
from pathlib import Path
import struct
import tempfile

from research_poc.core.candles import Candle1m
from research_poc.market_data.audit import audit_dataset

MANIFEST_VERSION = 1
COLUMNS = tuple(f.name for f in fields(Candle1m)) + ("available_at_ms",)
ROW = struct.Struct(">" + "q" * len(COLUMNS))


def json_bytes(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False).encode("utf-8")


def fingerprint(identity):
    return hashlib.sha256(json_bytes(identity)).hexdigest()


def file_hash(path):
    digest = hashlib.sha256()
    with path.open("rb") as source:
        for chunk in iter(lambda: source.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def month_for(timestamp):
    return (datetime(1970, 1, 1, tzinfo=timezone.utc) +
            timedelta(milliseconds=timestamp)).strftime("%Y-%m")


def record(candle):
    return tuple(getattr(candle, name) for name in COLUMNS)


def describe_rows(rows):
    if not rows:
        raise ValueError("empty partition")
    digest = hashlib.sha256()
    previous = -1
    for row in rows:
        if len(row) != len(COLUMNS) or any(type(v) is not int for v in row):
            raise ValueError("invalid canonical row")
        if row[0] <= previous:
            raise ValueError("partition timestamps not strictly increasing")
        previous = row[0]
        digest.update(ROW.pack(*row))
    return {"rows": len(rows), "first_ms": rows[0][0], "last_ms": rows[-1][0],
            "row_sha256": digest.hexdigest()}


class ParquetCodec:
    def __init__(self):
        import polars as pl
        self.pl = pl
        self.version = pl.__version__
        self.schema = {name: pl.Int64 for name in COLUMNS}

    def write(self, path, rows):
        frame = self.pl.DataFrame(rows, schema=self.schema, orient="row")
        frame.write_parquet(path, compression="zstd", row_group_size=8192)

    def read(self, path):
        frame = self.pl.read_parquet(path)
        if list(frame.schema.items()) != list(self.schema.items()):
            raise ValueError(f"unexpected Parquet schema: {path.name}")
        return frame.rows()


class MonthlyWriter:
    def __init__(self, directory, codec):
        self.directory, self.codec = directory, codec
        self.month = None
        self.rows = []
        self.partitions = []
        self.storage = []

    def accept(self, verified):
        for candle in verified.candles:
            # Fast path: one source is wholly within one UTC month.
            if self.month is None or candle.open_time_ms >= self.next_month_ms:
                month = month_for(candle.open_time_ms)
                self.flush()
                self.month = month
                start = datetime.strptime(month, "%Y-%m").replace(tzinfo=timezone.utc)
                end = start.replace(year=start.year + (start.month == 12), month=start.month % 12 + 1)
                self.next_month_ms = int(end.timestamp()) * 1000
            self.rows.append(record(candle))

    def flush(self):
        if not self.rows:
            return
        name = self.month + ".parquet"
        path = self.directory / name
        expected = describe_rows(self.rows)
        self.codec.write(path, self.rows)
        if describe_rows(self.codec.read(path)) != expected:
            raise ValueError(f"partition round-trip mismatch: {name}")
        self.partitions.append({"file": name, **expected})
        self.storage.append({"file": name, "sha256": file_hash(path), "bytes": path.stat().st_size})
        self.rows.clear()


def verify_published(directory, identity, codec):
    manifest = json.loads((directory / "manifest.json").read_text())
    if manifest["identity"] != identity or manifest["dataset_fingerprint"] != fingerprint(identity):
        raise ValueError("published dataset identity mismatch")
    physical = manifest["storage"]["partitions"]
    parts = identity["partitions"]
    if [p["file"] for p in physical] != [p["file"] for p in parts]:
        raise ValueError("published partition inventory mismatch")
    if {p.name for p in directory.iterdir()} != {"manifest.json", *(p["file"] for p in parts)}:
        raise ValueError("unexpected published files")
    for logical, stored in zip(parts, physical):
        path = directory / logical["file"]
        if path.stat().st_size != stored["bytes"] or file_hash(path) != stored["sha256"]:
            raise ValueError(f"published partition byte mismatch: {path.name}")
        if describe_rows(codec.read(path)) != {k: v for k, v in logical.items() if k != "file"}:
            raise ValueError(f"published logical row mismatch: {path.name}")
    return manifest


def build_dataset(root, codec=None):
    root = root.resolve(strict=True)
    output = root / "processed" / "canonical" / "1m"
    # Do not follow redirected output directories into the immutable raw tree.
    if output.resolve() != output:
        raise ValueError("canonical output path contains a symlink")
    codec = ParquetCodec() if codec is None else codec
    output.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix=".staging-", dir=output) as temp:
        staging = Path(temp)
        writer = MonthlyWriter(staging, codec)
        audit = audit_dataset(root, on_source=writer.accept)
        if not audit["matches_known_baseline"]:
            raise ValueError("source coverage differs from approved baseline")
        writer.flush()
        if sum(p["rows"] for p in writer.partitions) != audit["rows"]:
            raise ValueError("partition row accounting mismatch")
        identity = {"manifest_version": MANIFEST_VERSION, "columns": list(COLUMNS),
                    "row_encoding": "signed int64 big-endian in column order",
                    "audit": audit, "partitions": writer.partitions}
        key = fingerprint(identity)
        manifest = {"dataset_fingerprint": key, "identity": identity,
                    "storage": {"format": "parquet", "writer_version": codec.version,
                                "partitions": writer.storage}}
        final = output / key
        if final.is_symlink():
            raise ValueError("published path is a symlink")
        if final.exists():
            verify_published(final, identity, codec)
            reused = True
        else:
            (staging / "manifest.json").write_bytes(json_bytes(manifest) + b"\n")
            staging.rename(final)
            reused = False
        return {"dataset_fingerprint": key, "directory": str(final),
                "rows": audit["rows"], "missing_rows": audit["missing_rows"],
                "partitions": len(writer.partitions), "reused": reused}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dataset-root", required=True, type=Path)
    args = parser.parse_args()
    print(json.dumps(build_dataset(args.dataset_root), indent=2))


if __name__ == "__main__":
    main()
