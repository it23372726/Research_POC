"""Build and verify derived timeframe Parquet from a canonical dataset identity."""
import argparse
from dataclasses import fields
import hashlib
import json
from pathlib import Path
import re
import struct
import tempfile

from research_poc.core.candles import Candle1m, MINUTE_MS, SCHEMA_VERSION
from research_poc.market_data.aggregation import AGGREGATION_VERSION, INTERVALS, AggregatedCandle, aggregate_many
from research_poc.storage.canonical import (
    COLUMNS as PARENT_COLUMNS, ParquetCodec, describe_rows, file_hash, fingerprint, json_bytes, month_for,
)

COLUMNS = tuple(f.name for f in fields(AggregatedCandle))
ROW = struct.Struct(">" + "q" * (len(COLUMNS) - 2) + "??")


def describe(rows):
    if not rows:
        raise ValueError("empty derived partition")
    digest = hashlib.sha256()
    previous = None
    closed = complete = inputs = 0
    for row in rows:
        if (len(row) != len(COLUMNS) or any(type(v) is not int for v in row[:-2])
                or any(type(v) is not bool for v in row[-2:])):
            raise ValueError("invalid derived row types")
        if previous is not None and row[0] <= previous:
            raise ValueError("derived timestamps not strictly increasing")
        previous = row[0]
        observed, expected, is_closed, is_complete = row[-4:]
        if not 0 < observed <= expected or is_complete != (is_closed and observed == expected):
            raise ValueError("invalid derived completeness")
        inputs += observed
        closed += is_closed
        complete += is_complete
        digest.update(ROW.pack(*row))
    return {"rows": len(rows), "first_ms": rows[0][0], "last_ms": rows[-1][0],
            "closed_rows": closed, "complete_rows": complete, "input_rows": inputs,
            "row_sha256": digest.hexdigest()}


class DerivedCodec(ParquetCodec):
    def __init__(self):
        super().__init__()
        self.schema = {name: self.pl.Boolean if name in ("is_closed", "is_complete") else self.pl.Int64
                       for name in COLUMNS}


def parent_manifest(directory, key):
    if directory.resolve() != directory or not directory.is_dir():
        raise ValueError("invalid canonical dataset directory")
    if (directory / "manifest.json").is_symlink():
        raise ValueError("canonical manifest is a symlink")
    manifest = json.loads((directory / "manifest.json").read_text())
    identity = manifest["identity"]
    if manifest["dataset_fingerprint"] != key or fingerprint(identity) != key:
        raise ValueError("canonical manifest fingerprint mismatch")
    if (identity["manifest_version"] != 1 or identity["columns"] != list(PARENT_COLUMNS)
            or identity["row_encoding"] != "signed int64 big-endian in column order"
            or identity["audit"]["schema_version"] != SCHEMA_VERSION
            or manifest["storage"]["format"] != "parquet"):
        raise ValueError("unsupported canonical schema or storage")
    logical = identity["partitions"]
    physical = manifest["storage"]["partitions"]
    names = [p["file"] for p in logical]
    if (not names or names != sorted(set(names))
            or any(not re.fullmatch(r"[0-9]{4}-(0[1-9]|1[0-2])\.parquet", n) for n in names)
            or names != [p["file"] for p in physical]
            or {p.name for p in directory.iterdir()} != {"manifest.json", *names}):
        raise ValueError("invalid canonical partition inventory")
    audit = identity["audit"]
    if not audit["matches_known_baseline"] or audit["rows"] <= 0:
        raise ValueError("canonical baseline not verified")
    return manifest


def parent_candles(directory, manifest, codec):
    identity = manifest["identity"]
    audit = identity["audit"]
    count = 0
    first = last = None
    for logical, physical in zip(identity["partitions"], manifest["storage"]["partitions"]):
        path = directory / logical["file"]
        if path.is_symlink() or path.stat().st_size != physical["bytes"] or file_hash(path) != physical["sha256"]:
            raise ValueError(f"canonical partition byte mismatch: {path.name}")
        rows = codec.read(path)
        if describe_rows(rows) != {k: v for k, v in logical.items() if k != "file"}:
            raise ValueError(f"canonical partition logical mismatch: {path.name}")
        for row in rows:
            candle = Candle1m(*row[:-1])
            t = candle.open_time_ms
            if (row[-1] != candle.available_at_ms or not audit["first_ms"] <= t <= audit["last_ms"]
                    or (last is not None and t <= last)):
                raise ValueError("canonical timestamp or availability mismatch")
            if first is None:
                first = t
            last = t
            count += 1
            yield candle
    if (count, first, last) != (audit["rows"], audit["first_ms"], audit["last_ms"]):
        raise ValueError("canonical coverage mismatch")


class Sink:
    def __init__(self, directory, interval, codec):
        self.directory, self.interval, self.codec = directory, interval, codec
        self.month = None
        self.rows, self.logical, self.physical = [], [], []

    def accept(self, candle):
        month = month_for(candle.open_time_ms)
        if month != self.month:
            self.flush()
            self.month = month
        self.rows.append(tuple(getattr(candle, name) for name in COLUMNS))

    def flush(self):
        if not self.rows:
            return
        name = f"{self.interval}/{self.month}.parquet"
        path = self.directory / name
        path.parent.mkdir(exist_ok=True)
        expected = describe(self.rows)
        self.codec.write(path, self.rows)
        if describe(self.codec.read(path)) != expected:
            raise ValueError(f"derived round-trip mismatch: {name}")
        self.logical.append({"file": name, **expected})
        self.physical.append({"file": name, "bytes": path.stat().st_size, "sha256": file_hash(path)})
        self.rows.clear()


def verify_existing(directory, identity, codec):
    if directory.is_symlink() or any(p.is_symlink() for p in directory.rglob("*")):
        raise ValueError("symlink in published derived dataset")
    manifest = json.loads((directory / "manifest.json").read_text())
    if manifest["identity"] != identity or manifest["dataset_fingerprint"] != fingerprint(identity):
        raise ValueError("published derived identity mismatch")
    logical = identity["partitions"]
    physical = manifest["storage"]["partitions"]
    names = [p["file"] for p in logical]
    if (names != [p["file"] for p in physical]
            or {p.relative_to(directory).as_posix() for p in directory.rglob("*") if p.is_file()}
            != {"manifest.json", *names}):
        raise ValueError("published derived partition inventory mismatch")
    for expected, stored in zip(logical, physical):
        path = directory / expected["file"]
        if path.stat().st_size != stored["bytes"] or file_hash(path) != stored["sha256"]:
            raise ValueError(f"published derived byte mismatch: {expected['file']}")
        if describe(codec.read(path)) != {k: v for k, v in expected.items() if k != "file"}:
            raise ValueError(f"published derived logical mismatch: {expected['file']}")


def build_derived(root, parent_key, parent_codec=None, codec=None, *,
                  aggregation_version=AGGREGATION_VERSION):
    if not re.fullmatch(r"[0-9a-f]{64}", parent_key):
        raise ValueError("invalid parent fingerprint")
    root = root.resolve(strict=True)
    parent = root / "processed/canonical/1m" / parent_key
    manifest = parent_manifest(parent, parent_key)
    audit = manifest["identity"]["audit"]
    cutoff = audit["last_ms"] + MINUTE_MS
    output = root / "processed/derived" / parent_key
    if output.resolve() != output:
        raise ValueError("derived output path contains a symlink")
    output.mkdir(parents=True, exist_ok=True)
    parent_codec = ParquetCodec() if parent_codec is None else parent_codec
    codec = DerivedCodec() if codec is None else codec
    with tempfile.TemporaryDirectory(prefix=".staging-", dir=output) as temp:
        staging = Path(temp)
        sinks = {tf: Sink(staging, tf, codec) for tf in INTERVALS}
        for tf, candle in aggregate_many(parent_candles(parent, manifest, parent_codec), INTERVALS,
                                         cutoff_ms=cutoff, include_open=True,
                                         aggregation_version=aggregation_version):
            sinks[tf].accept(candle)
        logical, physical, summary = [], [], {}
        for tf, sink in sinks.items():
            sink.flush()
            if sum(p["input_rows"] for p in sink.logical) != audit["rows"]:
                raise ValueError(f"derived constituent accounting mismatch: {tf}")
            logical.extend(sink.logical)
            physical.extend(sink.physical)
            totals = {k: sum(p[k] for p in sink.logical) for k in ("rows", "closed_rows", "complete_rows", "input_rows")}
            summary[tf] = {**totals, "incomplete_rows": totals["rows"] - totals["complete_rows"],
                           "partitions": len(sink.logical)}
        identity = {"aggregation_version": aggregation_version, "parent_fingerprint": parent_key,
                    "cutoff_ms": cutoff, "intervals": dict(INTERVALS), "columns": list(COLUMNS),
                    "row_encoding": "signed int64 big-endian, followed by two boolean bytes",
                    "partitions": logical}
        key = fingerprint(identity)
        final = output / key
        reused = final.exists()
        if final.is_symlink():
            raise ValueError("derived destination is a symlink")
        if reused:
            verify_existing(final, identity, codec)
        else:
            result = {"dataset_fingerprint": key, "identity": identity,
                      "storage": {"format": "parquet", "writer_version": codec.version, "partitions": physical}}
            (staging / "manifest.json").write_bytes(json_bytes(result) + b"\n")
            staging.rename(final)
        return {"parent_fingerprint": parent_key, "dataset_fingerprint": key, "directory": str(final),
                "cutoff_ms": cutoff, "aggregation_version": aggregation_version, "timeframes": summary, "reused": reused}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dataset-root", type=Path, required=True)
    parser.add_argument("--dataset-fingerprint", required=True)
    parser.add_argument("--aggregation-version", type=int, choices=(1, 2), default=AGGREGATION_VERSION)
    args = parser.parse_args()
    print(json.dumps(build_derived(args.dataset_root, args.dataset_fingerprint,
                                   aggregation_version=args.aggregation_version), indent=2))


if __name__ == "__main__":
    main()
