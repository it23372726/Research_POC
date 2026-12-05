"""Batched Stage 1A verification. Retains immutable data and explicit review status."""
import argparse
import hashlib
import json
from pathlib import Path
import sys
import tempfile

from research_poc.market_data.source_crosscheck import FIELDS
from research_poc.market_data.source_quality import audit_all_runs, quality_digest
from research_poc.market_data.validation import (
    DEFAULT_REFERENCE, benchmark, compare_references, full_integrity,
)
from research_poc.storage.derived import build_derived
from research_poc.storage.history import HistoryStore

DEFAULT_CONFIG = Path(__file__).resolve().parents[4] / "config/dataset.local.json"
DIRECT_REFERENCE = DEFAULT_REFERENCE.with_name("direct_reference_groups.json")
BASELINE_PARENT = "4d985c1c093ead39be100f0931196495ee2c1e33f426bceb086380c62ed0d265"
BASELINE_V2 = "8c713e899e1308bb3b58c9e1bcd665f1bceebaf9c6264c75039a41e8b203a511"


def group_hash(rows):
    return hashlib.sha256("\n".join(",".join(str(r[k]) for k in FIELDS) for r in rows)
                          .encode("ascii")).hexdigest()


def direct_groups(store, fixture):
    if fixture["version"] != 1:
        raise ValueError("unsupported direct reference fixture")
    results = []
    for tf, start, end, count, digest in fixture["groups"]:
        result = store.query(tf, start_ms=start, end_ms=end, as_of_ms=end,
                             direction="forward", limit=count, include_incomplete=True)
        rows = result["rows"]
        results.append({"interval": tf, "start_ms": start, "end_ms": end,
                        "expected_rows": count, "observed_rows": len(rows),
                        "match": len(rows) == count and all(r["is_complete"] for r in rows)
                                 and group_hash(rows) == digest})
    return {"groups": len(results), "samples": sum(r["expected_rows"] for r in results),
            "all_match": bool(results) and all(r["match"] for r in results), "details": results}


def atomic_json(path, obj):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.is_symlink():
        raise ValueError("refusing to replace symlink")
    with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", dir=path.parent,
                                     prefix=".checkpoint-", delete=False) as f:
        tmp = Path(f.name)
        try:
            json.dump(obj, f, indent=2, sort_keys=True)
            f.write("\n")
            f.close()
            tmp.replace(path)
        finally:
            tmp.unlink(missing_ok=True)


def selection(config, root, canonical):
    if (root is None) != (canonical is None):
        raise ValueError("provide both dataset root and canonical fingerprint")
    if root is not None:
        return Path(root).resolve(strict=True), canonical
    saved = json.loads(Path(config).read_text())
    if saved["version"] != 1:
        raise ValueError("unsupported local configuration")
    return Path(saved["dataset_root"]).resolve(strict=True), saved["canonical_fingerprint"]


def checkpoint(root, canonical, config, *, skip_network=False):
    root = Path(root).resolve(strict=True)
    def progress(msg):
        print(msg, file=sys.stderr, flush=True)

    progress("Building trade-aware derived dataset v2")
    first = build_derived(root, canonical, aggregation_version=2)
    progress("Rebuilding and verifying reproducibility")
    second = build_derived(root, canonical, aggregation_version=2)
    if first["dataset_fingerprint"] != second["dataset_fingerprint"] or not second["reused"]:
        raise ValueError("derived v2 reproducibility failed")
    key = first["dataset_fingerprint"]
    if canonical == BASELINE_PARENT and key != BASELINE_V2:
        raise ValueError("derived v2 fingerprint differs from independent full raw-data run")
    store = HistoryStore(root, canonical, key)
    if store.aggregation_version != 2:
        raise ValueError("unexpected selected aggregation policy")
    progress("Verifying all partitions and comparing external reference groups")
    integrity = full_integrity(store)
    references = compare_references(store, json.loads(DEFAULT_REFERENCE.read_text()))
    direct = direct_groups(store, json.loads(DIRECT_REFERENCE.read_text()))
    progress("Measuring warm historical queries")
    timings = benchmark(store)
    quality = None
    if not skip_network:
        progress("Checking every zero-trade run against direct Binance REST")
        quality = audit_all_runs(store)
    integrity_ok = integrity == {"canonical_partitions_verified": 85, "derived_partitions_verified": 680}
    geometry_ok = integrity_ok and references["all_match"] and direct["all_match"]
    source_ok = (quality is not None and not quality["different_runs"] and not quality["failed_runs"]
                 and not quality["known_disputed_windows"])
    status = ("verified_within_sample_scope" if geometry_ok and source_ok else
              "blocked_geometry_validation" if not geometry_ok else "pending_source_review")
    report = {"version": 1, "status": status, "aggregation_version": 2,
              "canonical_fingerprint": canonical, "derived_fingerprint": key,
              "first_build": first, "repeated_build": second, "integrity": integrity,
              "reference_comparison": references, "direct_reference_groups": direct,
              "warm_query_benchmarks": timings, "quality": quality,
              "quality_fingerprint": quality_digest(quality) if quality is not None else None,
              "geometry_checks_pass": geometry_ok, "source_review_pass": source_ok}
    # Reports/config contain private paths and evidence, never commit them.
    report_path = root / "stage1a_checkpoint.json"
    report_fingerprint = quality_digest(report)
    evidence_path = root / "reports/stage1a" / f"{key}-{report_fingerprint}.json"
    if evidence_path.parent.resolve() != evidence_path.parent:
        raise ValueError("checkpoint evidence directory contains a symlink")
    if evidence_path.exists():
        if evidence_path.is_symlink() or quality_digest(json.loads(evidence_path.read_text())) != report_fingerprint:
            raise ValueError("existing checkpoint evidence differs")
    else:
        atomic_json(evidence_path, report)
    atomic_json(report_path, report)
    # Do not select a failed geometry version. A source-pending selection is
    # explicitly provisional and intended only for inspection, not training.
    if geometry_ok:
        atomic_json(config, {"version": 1, "dataset_root": str(root),
                             "canonical_fingerprint": canonical, "derived_fingerprint": key,
                             "aggregation_version": 2, "status": status,
                             "quality_report": str(evidence_path), "report_fingerprint": report_fingerprint,
                             "quality_fingerprint": report["quality_fingerprint"]})
    return {"status": status, "canonical_fingerprint": canonical, "derived_fingerprint": key,
            "integrity": integrity, "reference_comparison": references,
            "direct_reference_groups": direct, "geometry_checks_pass": geometry_ok,
            "source_review_pass": source_ok,
            "quality_summary": {k: v for k, v in quality.items() if k not in ("details", "candidate_windows")} if quality else None,
            "report": str(report_path), "report_fingerprint": report_fingerprint, "config_written": geometry_ok}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", type=Path, default=DEFAULT_CONFIG)
    parser.add_argument("--dataset-root", type=Path)
    parser.add_argument("--canonical-fingerprint")
    parser.add_argument("--skip-network", action="store_true")
    args = parser.parse_args()
    root, canonical = selection(args.config, args.dataset_root, args.canonical_fingerprint)
    result = checkpoint(root, canonical, args.config, skip_network=args.skip_network)
    print(json.dumps(result, indent=2))
    # A provisional result is not acceptance. Preserve the complete local report.
    return 0 if result["status"] == "verified_within_sample_scope" else 2


if __name__ == "__main__":
    raise SystemExit(main())
