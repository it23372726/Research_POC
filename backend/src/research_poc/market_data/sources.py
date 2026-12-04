"""Verified Binance BTCUSDT 1m sources; no writes to raw data."""

import csv
import hashlib
import io
import json
import re
import zipfile
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from pathlib import Path

from research_poc.core.candles import (
    BASE_VOLUME_PLACES, MINUTE_MS, PRICE_PLACES, QUOTE_VOLUME_PLACES,
    Candle1m, parse_units,
)

HEADER = tuple("open_time,open,high,low,close,volume,close_time,quote_volume,count,taker_buy_volume,taker_buy_quote_volume,ignore".split(","))
START = datetime(2019, 9, 8, 17, 57, tzinfo=timezone.utc)
ARCHIVE_START = datetime(2020, 1, 1, tzinfo=timezone.utc)
END = datetime(2026, 10, 1, tzinfo=timezone.utc)
MAX_SOURCE_BYTES = 32 * 1024 * 1024


def epoch_ms(dt: datetime) -> int:
    return (dt - datetime(1970, 1, 1, tzinfo=timezone.utc)) // timedelta(milliseconds=1)


@dataclass(frozen=True, slots=True)
class Source:
    path: str  # relative to dataset root, never absolute
    kind: str
    start_ms: int
    end_ms: int  # exclusive

    @property
    def checksum_path(self) -> str:
        return self.path + (".CHECKSUM" if self.kind == "archive" else ".sha256")


@dataclass(frozen=True, slots=True)
class VerifiedSource:
    source: Source
    sha256: str
    checksum_sha256: str
    checksum_authority: str
    format: str
    candles: tuple[Candle1m, ...]


def expected_sources() -> tuple[Source, ...]:
    """Explicit acquisition contract, including the first partial UTC day."""
    result = []
    start = START
    while start < ARCHIVE_START:
        end = start.replace(hour=0, minute=0, second=0, microsecond=0) + timedelta(days=1)
        result.append(Source(f"raw/api_recovery/klines/1m/BTCUSDT-1m-{start:%Y-%m-%d}.json",
                             "api", epoch_ms(start), epoch_ms(end)))
        start = end
    while start < END:
        end = start.replace(year=start.year + (start.month == 12), month=start.month % 12 + 1)
        result.append(Source(f"raw/klines/1m/BTCUSDT-1m-{start:%Y-%m}.zip",
                             "archive", epoch_ms(start), epoch_ms(end)))
        start = end
    return tuple(result)


def discover(root: Path) -> tuple[Source, ...]:
    sources = expected_sources()
    expected = {s.path for s in sources}
    missing = [p for s in sources for p in (s.path, s.checksum_path) if not (root / p).is_file()]
    actual = {p.relative_to(root).as_posix()
              for folder, ext in (("raw/klines/1m", "zip"), ("raw/api_recovery/klines/1m", "json"))
              for p in (root / folder).glob(f"BTCUSDT-1m-*.{ext}") if p.is_file()}
    unexpected = sorted(actual - expected)
    if missing or unexpected:
        raise ValueError(f"source inventory mismatch: missing={missing}; unexpected={unexpected}")
    return sources


def read_limited(path: Path, limit: int = MAX_SOURCE_BYTES) -> bytes:
    with path.open("rb") as handle:
        payload = handle.read(limit + 1)
    if len(payload) > limit:
        raise ValueError("source exceeds size limit")
    return payload


def parse_row(row: list) -> Candle1m:
    if not isinstance(row, list) or len(row) != 12:
        raise ValueError("expected 12 kline fields")
    return Candle1m(
        parse_units(row[0], 0), parse_units(row[6], 0),
        *(parse_units(row[i], PRICE_PLACES) for i in (1, 2, 3, 4)),
        parse_units(row[5], BASE_VOLUME_PLACES), parse_units(row[7], QUOTE_VOLUME_PLACES),
        parse_units(row[8], 0), parse_units(row[9], BASE_VOLUME_PLACES),
        parse_units(row[10], QUOTE_VOLUME_PLACES),
    )


def read_source(root: Path, source: Source) -> VerifiedSource:
    """Verify bytes first, then validate one bounded source before returning rows."""
    try:
        if source.kind not in ("api", "archive"):
            raise ValueError("unknown source kind")
        payload = read_limited(root / source.path)
        sidecar = read_limited(root / source.checksum_path, 4096)
        parts = sidecar.decode("ascii").split()
        expected_parts = 2 if source.kind == "archive" else 1
        if len(parts) != expected_parts or not re.fullmatch(r"[0-9a-fA-F]{64}", parts[0]):
            raise ValueError("invalid checksum file")
        if source.kind == "archive" and parts[1] != Path(source.path).name:
            raise ValueError("checksum filename mismatch")
        digest = hashlib.sha256(payload).hexdigest()
        if digest != parts[0].lower():
            raise ValueError("SHA-256 mismatch")
        if source.kind == "archive":
            member = Path(source.path).with_suffix(".csv").name
            with zipfile.ZipFile(io.BytesIO(payload)) as archive:
                if archive.namelist() != [member] or archive.getinfo(member).file_size > MAX_SOURCE_BYTES:
                    raise ValueError("unexpected ZIP member or size")
                with archive.open(member) as handle:
                    reader = csv.reader(io.TextIOWrapper(handle, encoding="utf-8", newline=""), strict=True)
                    first = next(reader, None)
                    if tuple(first or ()) == HEADER:
                        fmt = "csv_headered"
                        rows = tuple(parse_row(row) for row in reader)
                    else:
                        fmt = "csv_headerless"
                        rows = (parse_row(first),) + tuple(parse_row(row) for row in reader)
            authority = "binance_published"
        else:
            body = json.loads(payload)
            if not isinstance(body, list):
                raise ValueError("expected API row array")
            rows = tuple(parse_row(row) for row in body)
            fmt, authority = "api_json", "local_recovery"
        if not rows:
            raise ValueError("empty source")
        previous = source.start_ms - MINUTE_MS
        for row in rows:
            if not source.start_ms <= row.open_time_ms < source.end_ms:
                raise ValueError("candle outside source period")
            if row.open_time_ms <= previous:
                raise ValueError("duplicate or unordered timestamp")
            previous = row.open_time_ms
        return VerifiedSource(source, digest, hashlib.sha256(sidecar).hexdigest(), authority, fmt, rows)
    except (OSError, ValueError, TypeError, zipfile.BadZipFile, csv.Error, RuntimeError) as exc:
        raise ValueError(f"{source.path}: {exc}") from exc
