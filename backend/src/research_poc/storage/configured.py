"""Explicit provisional dataset selection for chart/inspection consumers.

Quality annotations are retrospective metadata, not point-in-time ML features.
This module does not grant research or market-engine acceptance.
"""
import argparse
import json
from pathlib import Path

from research_poc.market_data.checkpoint import DEFAULT_CONFIG
from research_poc.market_data.source_quality import quality_digest, query_quality
from research_poc.storage.history import HistoryStore


class InspectionHistory:
    """Read-only configured history; never silently discard disputed candles."""

    def __init__(self, config=DEFAULT_CONFIG, *, reader=None):
        data = json.loads(Path(config).read_text())
        if data["version"] != 1 or data["aggregation_version"] != 2:
            raise ValueError("unsupported inspection configuration")
        report = json.loads(Path(data["quality_report"]).read_text())
        if quality_digest(report) != data["report_fingerprint"]:
            raise ValueError("inspection report fingerprint mismatch")
        for key in ("canonical_fingerprint", "derived_fingerprint", "aggregation_version",
                    "status", "quality_fingerprint"):
            if report[key] != data[key]:
                raise ValueError(f"inspection report/config mismatch: {key}")
        if not report["geometry_checks_pass"]:
            raise ValueError("inspection dataset failed geometry checks")
        self.quality = report["quality"]
        if self.quality is not None:
            if (quality_digest(self.quality) != data["quality_fingerprint"] or
                    self.quality["canonical_fingerprint"] != data["canonical_fingerprint"]):
                raise ValueError("quality evidence fingerprint mismatch")
        elif data["quality_fingerprint"] is not None:
            raise ValueError("missing quality evidence")
        self.store = HistoryStore(Path(data["dataset_root"]), data["canonical_fingerprint"],
                                  data["derived_fingerprint"], reader=reader)
        if self.store.aggregation_version != 2:
            raise ValueError("inspection requires trade-aware v2")
        self.status = data["status"]
        self.quality_fingerprint = data["quality_fingerprint"]

    def query(self, interval, **kwargs):
        page = self.store.query(interval, **kwargs)
        page["inspection_metadata"] = {
            "status": self.status,
            "quality_fingerprint": self.quality_fingerprint,
            "retrospective_not_model_features": True,
            "annotations": [
                {"open_time_ms": row["open_time_ms"],
                 "source_quality": query_quality(row, self.quality) if self.quality is not None
                                   else "unverified_source_window",
                 "has_trades": row["trade_count"] > 0}
                for row in page["rows"]
            ],
        }
        return page


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", type=Path, default=DEFAULT_CONFIG)
    parser.add_argument("--interval", required=True)
    for name in ("start-ms", "end-ms", "as-of-ms"):
        parser.add_argument("--"+name, type=int, required=True)
    parser.add_argument("--limit", type=int, default=1500)
    parser.add_argument("--direction", choices=("forward", "backward"), default="backward")
    parser.add_argument("--cursor-ms", type=int)
    parser.add_argument("--include-incomplete", action="store_true")
    args = parser.parse_args()
    store = InspectionHistory(args.config)
    print(json.dumps(store.query(args.interval, start_ms=args.start_ms, end_ms=args.end_ms,
                                as_of_ms=args.as_of_ms, limit=args.limit,
                                direction=args.direction, cursor_ms=args.cursor_ms,
                                include_incomplete=args.include_incomplete), indent=2))


if __name__ == "__main__":
    main()
