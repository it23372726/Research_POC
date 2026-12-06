"""Bounded local diagnostic run artifacts and as-of read projection."""
import argparse
import hashlib
import json
from pathlib import Path

from research_poc.engine.contracts import SCHEMA_VERSION, M15
from research_poc.engine.runner import REGISTRY, run_engine
from research_poc.market_data.checkpoint import DEFAULT_CONFIG, atomic_json
from research_poc.market_data.source_quality import quality_digest

ENGINE_CONFIG = DEFAULT_CONFIG.with_name("engine.local.json")


def inputs(store, tf, start, end):
    rows, cursor = [], None
    while True:
        page = store.query(tf, start_ms=start, end_ms=end, as_of_ms=end,
                           direction="forward", limit=5000, cursor_ms=cursor, include_incomplete=True)
        rows.extend(page["rows"])
        if not page["has_more"]:
            return rows
        next_cursor = page["next_cursor_ms"]
        if type(next_cursor) is not int or (cursor is not None and next_cursor <= cursor):
            raise ValueError("invalid input cursor")
        cursor = next_cursor


def identities(view):
    return {"canonical_fingerprint": view.store.canonical_key,
            "derived_fingerprint": view.store.derived_key,
            "aggregation_version": view.store.aggregation_version,
            "quality_fingerprint": view.quality_fingerprint}


def source_hash():
    return hashlib.sha256(b"".join(Path(__file__).with_name(name).read_bytes()
                                   for name in ("contracts.py", "runner.py", "artifacts.py"))).hexdigest()


def build(view, start, end, config=ENGINE_CONFIG):
    from research_poc.engine.runner import MAX_SPAN, H4
    if not 0 < end-start <= MAX_SPAN or start % H4 or end % M15 or end > view.store.cutoff:
        raise ValueError("run outside bounded aligned coverage")
    first = view.store.canonical_parts["1m"][0][0]["first_ms"]
    if start < first:
        raise ValueError("run begins before dataset")
    decision = inputs(view.store, "15m", start, end)
    context = inputs(view.store, "4h", start, end)
    report = {"schema_version": SCHEMA_VERSION, **identities(view), "source_sha256": source_hash(),
              "start_ms": start, "end_ms": end, "initialization": "empty_diagnostic_state",
              "gap_policy": "diagnostic_per_timeframe_reset", "research_accepted": False,
              "runs": {key: run_engine(key, start, end, decision, context) for key in REGISTRY}}
    # Convert tuples into the canonical JSON representation before hashing.
    report = json.loads(json.dumps(report, allow_nan=False))
    key = quality_digest(report)
    root = view.store.canonical_dir.parents[3]
    path = root/"reports/engine"/(key+".json")
    if path.exists():
        if path.is_symlink() or quality_digest(json.loads(path.read_text())) != key:
            raise ValueError("existing engine artifact differs")
    else:
        atomic_json(path, report)
    atomic_json(config, {"version": 1, "path": str(path), "fingerprint": key})
    return {"run_fingerprint": key, "start_ms": start, "end_ms": end,
            "diagnostic_only": True, "runs": {k: {"events": len(r["events"]), "snapshots": len(r["snapshots"])}
                                            for k, r in report["runs"].items()}}


def load(view, config=ENGINE_CONFIG):
    if not Path(config).exists():
        return None
    pointer = json.loads(Path(config).read_text())
    if pointer["version"] != 1:
        raise ValueError("unsupported engine selection")
    path = Path(pointer["path"])
    root = view.store.canonical_dir.parents[3]/"reports/engine"
    if path.resolve() != path or path.parent != root or path.name != pointer["fingerprint"]+".json":
        raise ValueError("invalid engine artifact path")
    report = json.loads(path.read_text())
    if quality_digest(report) != pointer["fingerprint"] or report["schema_version"] != SCHEMA_VERSION:
        raise ValueError("invalid engine artifact identity")
    if report["source_sha256"] != source_hash() or any(report[k] != v for k,v in identities(view).items()):
        raise ValueError("engine artifact does not match selected code/data")
    return pointer["fingerprint"], report


def project(artifact, engine_id, start, end, cutoff):
    if artifact is None:
        return {"available": False, "reason": "No local diagnostic run selected"}
    key, report = artifact
    if engine_id not in report["runs"]:
        raise ValueError("unknown engine")
    run = report["runs"][engine_id]
    base = {"available": True, "run_fingerprint": key, "engine_id": engine_id,
            "engine_ids": list(report["runs"]), "version": run["version"], "diagnostic_only": True,
            "research_accepted": False, "start_ms": report["start_ms"], "end_ms": report["end_ms"],
            "as_of_ms": cutoff, "canonical_fingerprint": report["canonical_fingerprint"],
            "derived_fingerprint": report["derived_fingerprint"], "quality_fingerprint": report["quality_fingerprint"]}
    covered = report["start_ms"] <= cutoff <= report["end_ms"]
    states = [s for s in run["snapshots"] if s["at_ms"] <= cutoff] if covered else []
    events = [e for e in run["events"] if e["confirmed_at_ms"] <= cutoff
              and e["confirmed_at_ms"] > start and e["origin_ms"] < end] if covered else []
    # Exact prices on wire; no future state or future level termination metadata.
    state = states[-1] if states else None
    if state:
        state = {**state, "levels": [{**l, "price_units": str(l["price_units"])} for l in state["levels"]]}
    return {**base, "in_range": covered, "snapshot": state,
            "events": [{**e, "level_price_units": str(e["level_price_units"])} for e in events]}


def main():
    from research_poc.storage.configured import InspectionHistory
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--start-ms", type=int, default=1714521600000)
    parser.add_argument("--end-ms", type=int, default=1715126400000)
    args = parser.parse_args()
    print(json.dumps(build(InspectionHistory(), args.start_ms, args.end_ms), indent=2))


if __name__ == "__main__":
    main()
