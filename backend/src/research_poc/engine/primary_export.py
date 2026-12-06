"""Immutable monthly candidate state, event and swing ledgers; not training data.

Full chronological run, independent of UI. No strategy or future outcome fields.
"""
import argparse
from collections import Counter
from dataclasses import asdict
from datetime import datetime, timezone
from functools import lru_cache
import hashlib
import json
from pathlib import Path
import re
import sys
import tempfile

from research_poc.engine.contracts import CompletedCandle, M15, H4
from research_poc.engine.reference15 import Settings, START, SOURCE_SHA256
from research_poc.engine.primary4 import CombinedCandidate, PrimarySettings
from research_poc.engine.reference_artifact import trace_bytes, project as project_reference
from research_poc.engine.artifacts import identities
from research_poc.market_data.checkpoint import DEFAULT_CONFIG, atomic_json
from research_poc.market_data.source_quality import quality_digest

VERSION = 1
ENGINE_ID = "reference15-primary4"
CONFIG = DEFAULT_CONFIG.with_name("primary_history.local.json")
# First fully observed 4h boundary after launch and the known 19:00 UTC gap.
FULL_START = 1567972800000
PROFILES = {"pine_reference": START, "research_full_candidate": FULL_START}
BASELINE = "8c713e899e1308bb3b58c9e1bcd665f1bceebaf9c6264c75039a41e8b203a511"

STATE_INTS = ("at_ms","open_time_ms","open_price_units","high_price_units","low_price_units",
    "close_price_units","base_volume_units","quote_volume_units","trade_count",
    "high_source_ms","low_source_ms","direction","phase","evidence_direction")
LEVEL_PREFIXES = ("weak_high","weak_low","strong_high","strong_low")
LEVEL_FIELDS = ("price_units","origin_ms","source_minute_ms","qualified_at_ms")
STATE_INTS += tuple(f"{p}_{f}" for p in LEVEL_PREFIXES for f in LEVEL_FIELDS)
STATE_FLOATS = ("noise_before","atr15_before","vol4_before","structure_scale","evidence_bull","evidence_bear")
EVENT_INTS = ("at_ms","direction","level_price_units","origin_ms","source_minute_ms",
    "qualified_at_ms","trigger_open_ms","transition_anchor_ms","promoted_price_units",
    "promoted_origin_ms","promoted_source_minute_ms","promoted_qualified_at_ms")
PIVOT_INTS = ("at_ms","side","close_units","price_units","origin_ms","source_minute_ms",
    "counter_close_units","counter_price_units","counter_origin_ms","counter_source_minute_ms")


PRIMARY_LEVELS=("primary_weak","primary_protected","primary_reclaim","primary_priming")
PRIMARY_FIELDS=("price_units","origin_ms","source_minute_ms","qualified_at_ms")

def schemas(pl):
    return {
        "states": {**dict.fromkeys(STATE_INTS,pl.Int64), **dict.fromkeys(STATE_FLOATS,pl.Float64),
                   "ready":pl.Boolean,"confirmed":pl.Boolean,"trace_json":pl.String,
                   "primary_ready":pl.Boolean,"primary_direction":pl.Int64,"primary_phase":pl.Int64,
                   "primary_leg":pl.Int64,"primary_cycle":pl.String,"primary_revision":pl.Int64,
                   **{f"{p}_{f}":pl.Int64 for p in PRIMARY_LEVELS for f in PRIMARY_FIELDS},
                   **{f"{p}_provenance":pl.String for p in PRIMARY_LEVELS},
                   **{f"{p}_geometry":pl.String for p in PRIMARY_LEVELS},
                   "primary_impulse_price_units":pl.Int64,"primary_candidate_price_units":pl.Int64,
                   "primary_pullback_price_units":pl.Int64,"primary_recovery_price_units":pl.Int64,
                   "shared_evidence_bull":pl.Float64,"shared_evidence_bear":pl.Float64,"shared_evidence_direction":pl.Int64},
        "events": {**dict.fromkeys(EVENT_INTS,pl.Int64),"kind":pl.String,
                   "provenance":pl.String,"trace_json":pl.String},
        "pivots": {**dict.fromkeys(PIVOT_INTS,pl.Int64),"provenance":pl.String},
        "primary_events": {**dict.fromkeys(EVENT_INTS,pl.Int64),"kind":pl.String,"provenance":pl.String,
                           "promoted_provenance":pl.String,"geometry":pl.String,"promoted_geometry":pl.String,"trace_json":pl.String},
    }


def month(t):
    return datetime.fromtimestamp(t/1000, timezone.utc).strftime("%Y-%m")


def json_line(obj):
    return json.dumps(obj,sort_keys=True,separators=(",",":"),allow_nan=False)


def digest_rows(rows):
    h=hashlib.sha256()
    for row in rows:
        h.update(json_line(row).encode())
        h.update(b"\n")
    return h.hexdigest()


def file_hash(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f,"sha256").hexdigest()


def code_hash():
    h=hashlib.sha256()
    for name in ("contracts.py","reference15.py","reference_artifact.py","history_export.py","primary4.py","primary_export.py"):
        h.update(name.encode()+b"\0")
        h.update(Path(__file__).with_name(name).read_bytes())
    return h.hexdigest()


def level_fields(p):
    if p is None:
        return dict.fromkeys(LEVEL_FIELDS)
    return dict(price_units=p["wick"]["units"],origin_ms=p["wick"]["bar_ms"],
                source_minute_ms=p["wick"]["minute_ms"],qualified_at_ms=p["qualified_bar_ms"]+M15)


def records(row, trace):
    """Typed strategy-facing candidate columns and separate forensic trace."""
    t=trace["at_ms"]
    if t!=row["available_at_ms"] or t!=row["open_time_ms"]+M15:
        raise ValueError("state timestamp mismatch")
    serial=json_line(trace)
    state={k:row[k] for k in STATE_INTS[:11] if k!="at_ms"}
    state.update(at_ms=t,direction=trace["direction"],phase=trace["phase"],
                 evidence_direction=trace["evidence"]["direction"],ready=trace["ready"],
                 confirmed=trace["confirmed"],trace_json=serial)
    state.update({k:trace[k] for k in STATE_FLOATS[:4]})
    state.update(evidence_bull=trace["evidence"]["bull"],evidence_bear=trace["evidence"]["bear"])
    for role,group in (("weak",trace["weak"]),("strong",trace["protected"])):
        for side,label in (("1","high"),("-1","low")):
            p=group.get(side)
            if p is not None and p["qualified_bar_ms"]+M15>t:
                raise ValueError("future structural level")
            state.update({f"{role}_{label}_{k}":v for k,v in level_fields(p).items()})
    event=None
    e=trace["event"]
    if e is not None:
        p=e["broken"]
        fields=level_fields(p)
        if not fields["origin_ms"]<fields["qualified_at_ms"]<=t or e["trigger_bar_ms"]+M15!=t:
            raise ValueError("future or invalid event timing")
        event=dict(at_ms=t,kind=e["kind"],direction=e["direction"],
                   level_price_units=fields.pop("price_units"),**fields,
                   trigger_open_ms=e["trigger_bar_ms"],transition_anchor_ms=e["transition_anchor_ms"],
                   provenance=p["provenance"],trace_json=serial)
        event.update({"promoted_"+k:v for k,v in level_fields(e["promoted"]).items()})
    pivot=None
    p=trace["pivot"]
    if p is not None:
        w=p["wick"]
        if p["qualified_bar_ms"]+M15!=t or not w["bar_ms"]<t or not w["minute_ms"]<t:
            raise ValueError("future or invalid pivot")
        c=p["counter_wick"]
        pivot=dict(at_ms=t,side=p["side"],close_units=p["close_units"],price_units=w["units"],
                   origin_ms=w["bar_ms"],source_minute_ms=w["minute_ms"],provenance=p["provenance"],
                   counter_close_units=p["counter_close"],counter_price_units=c["units"] if c else None,
                   counter_origin_ms=c["bar_ms"] if c else None,counter_source_minute_ms=c["minute_ms"] if c else None)
    primary=trace["primary"]
    state.update(primary_ready=primary["ready"],primary_direction=primary["direction"],
                 primary_phase=primary["phase"],primary_leg=primary["leg"],
                 primary_cycle=primary["cycle"],primary_revision=primary["revision"])
    for name in PRIMARY_LEVELS:
        lv=primary[name.removeprefix("primary_")]
        if lv and lv["qualified_at_ms"]>t:
            raise ValueError("future primary level")
        for field in PRIMARY_FIELDS:
            state[name+"_"+field]=(lv["qualified_at_ms"] if field=="qualified_at_ms" else lv["point"][field]) if lv else None
        state[name+"_provenance"]=lv["provenance"] if lv else None
        state[name+"_geometry"]=lv["point"]["geometry"] if lv else None
    for name in ("impulse","candidate","pullback","recovery"):
        g=primary[name]
        state["primary_"+name+"_price_units"]=g["point"]["price_units"] if g else None
    for name in ("bull","bear","direction"):
        state["shared_evidence_"+name]=trace["shared_evidence_after"][name]
    primary_event=None
    e=trace["primary_event"]
    if e is not None:
        p=e["broken"]
        promoted=e["promoted"]
        if t%H4 or e["at_ms"]!=t or not p["point"]["origin_ms"]<p["qualified_at_ms"]<=t:
            raise ValueError("invalid primary event timing")
        primary_event=dict(at_ms=t,kind=e["kind"],direction=e["direction"],
            level_price_units=p["point"]["price_units"],origin_ms=p["point"]["origin_ms"],
            source_minute_ms=p["point"]["source_minute_ms"],qualified_at_ms=p["qualified_at_ms"],
            trigger_open_ms=e["trigger_open_ms"],transition_anchor_ms=e["transition_anchor_ms"],
            provenance=p["provenance"],promoted_provenance=promoted["provenance"] if promoted else None,
            geometry=p["point"]["geometry"],promoted_geometry=promoted["point"]["geometry"] if promoted else None,
            trace_json=serial)
        for f in PRIMARY_FIELDS:
            primary_event["promoted_"+f]=(promoted["qualified_at_ms"] if f=="qualified_at_ms" else promoted["point"][f]) if promoted else None
    return state,event,pivot,primary_event


def input_rows(store,start,end):
    cursor=None
    while True:
        page=store.query("15m",start_ms=start,end_ms=end,as_of_ms=end,
                         direction="forward",limit=5000,cursor_ms=cursor,include_incomplete=True)
        yield from page["rows"]
        if not page["has_more"]:
            break
        next_cursor=page["next_cursor_ms"]
        if type(next_cursor) is not int or (cursor is not None and next_cursor<=cursor):
            raise ValueError("nonadvancing input cursor")
        cursor=next_cursor


def root_for(view):
    return view.store.canonical_dir.parents[3]/"reports/smc_primary"


def verify_file(directory, part, pl, schema, *, logical=False):
    path=directory/part["file"]
    if path.resolve()!=path or path.stat().st_size!=part["bytes"] or file_hash(path)!=part["sha256"]:
        raise ValueError("engine partition byte mismatch")
    if list(pl.scan_parquet(path).collect_schema().items())!=list(schema.items()):
        raise ValueError("engine partition schema mismatch")
    if logical:
        rows=pl.read_parquet(path).rows(named=True)
        if len(rows)!=part["rows"] or digest_rows(rows)!=part["row_sha256"]:
            raise ValueError("engine partition logical mismatch")
    return path


def build(view,settings,profile="research_full_candidate",end=None,config=CONFIG,*,primary=PrimarySettings()):
    import polars as pl
    if profile not in PROFILES:
        raise ValueError("unknown initialization profile")
    store=view.store
    start=PROFILES[profile]
    end=store.cutoff if end is None else end
    if type(end) is not int or not start<end<=store.cutoff or end%M15:
        raise ValueError("invalid run boundary")
    # The launch-boundary profile is tied to this frozen audited baseline.
    if store.derived_key!=BASELINE or store.aggregation_version!=2:
        raise ValueError("history candidate requires frozen v2 baseline")
    root=root_for(view)
    if root.resolve()!=root:
        raise ValueError("engine report directory contains symlink")
    root.mkdir(parents=True,exist_ok=True)
    schema=schemas(pl)
    engine=CombinedCandidate(settings,primary,start_ms=start)
    counts=Counter()
    warm=0
    primary_counts=Counter()
    prefix=[]
    prefix_end=min(end,start+7*86400000)
    parts=[]
    current_month=None
    buffers={k:[] for k in schema}
    with tempfile.TemporaryDirectory(prefix=".build-",dir=root) as temp:
        staging=Path(temp)
        def flush():
            if current_month is None:
                return
            for table,rows in buffers.items():
                if not rows:
                    continue
                frame=pl.DataFrame(rows,schema=schema[table],strict=True)
                if any(set(row)!=set(schema[table]) for row in rows):
                    raise ValueError("unexpected export column inventory")
                name=f"{table}/{current_month}.parquet"
                path=staging/name
                path.parent.mkdir(exist_ok=True)
                frame.write_parquet(path,compression="zstd")
                part=dict(table=table,file=name,rows=len(rows),first_ms=rows[0]["at_ms"],
                          last_ms=rows[-1]["at_ms"],row_sha256=digest_rows(rows),
                          bytes=path.stat().st_size,sha256=file_hash(path))
                verify_file(staging,part,pl,schema[table],logical=True)
                parts.append(part)
                rows.clear()
            print("Exported "+current_month,file=sys.stderr,flush=True)

        for row in input_rows(store,start,end):
            result=engine.step(CompletedCandle.from_row("15m",row))
            if result["at_ms"]<=prefix_end:
                prefix.append(result)
            trace=json.loads(trace_bytes(result))
            m=month(result["at_ms"])
            if m!=current_month:
                flush()
                current_month=m
            state,event,pivot,primary_event=records(row,trace)
            buffers["states"].append(state)
            if not state["ready"]:
                warm+=1
            if event is not None:
                buffers["events"].append(event)
                counts[event["kind"]]+=1
            if pivot is not None:
                buffers["pivots"].append(pivot)
            if primary_event is not None:
                buffers["primary_events"].append(primary_event)
                primary_counts[primary_event["kind"]]+=1
        flush()
        if engine.internal.next_open!=end:
            raise ValueError("run did not reach requested boundary")
        independent=CombinedCandidate(settings,primary,start_ms=start)
        check=[independent.step(CompletedCandle.from_row("15m",row))
               for row in input_rows(store,start,prefix_end)]
        if independent.internal.next_open!=prefix_end or trace_bytes(check)!=trace_bytes(prefix):
            raise ValueError("independent prefix replay mismatch")
        prefix_hash=hashlib.sha256(trace_bytes(prefix)).hexdigest()
        totals={k:sum(p["rows"] for p in parts if p["table"]==k) for k in schema}
        if totals["states"]!=(end-start)//M15 or totals["events"]!=sum(counts.values()):
            raise ValueError("state/event accounting mismatch")
        if totals["primary_events"]!=sum(primary_counts.values()):
            raise ValueError("primary event accounting mismatch")
        identity={"schema_version":VERSION,**identities(view),"engine_id":ENGINE_ID,
                  "source_sha256":SOURCE_SHA256,"code_sha256":code_hash(),"settings":asdict(settings),"primary_settings":asdict(primary),
                  "profile":profile,"start_ms":start,"end_ms":end,
                  "reference_parity_verified":False,"research_accepted":False,
                  "gap_policy":"fail_on_missing_or_incomplete","context_structure":"primary_goal1_candidate",
                  "totals":totals,"event_counts":dict(counts),"warmup_rows":warm,"primary_event_counts":dict(primary_counts),
                  "prefix_rows":len(prefix),"prefix_sha256":prefix_hash,
                  "source_quality_policy":"retrospective review unresolved; not training approved",
                  "columns":{k:list(v) for k,v in schema.items()},
                  "partitions":[{k:v for k,v in p.items() if k not in ("bytes","sha256")} for p in parts]}
        key=quality_digest(identity)
        manifest={"fingerprint":key,"identity":identity,"storage":{"writer":pl.__version__,"partitions":parts}}
        final=root/key
        if final.exists():
            existing=read_manifest(final,key)
            if existing["identity"]!=identity:
                raise ValueError("existing engine identity differs")
            for part in existing["storage"]["partitions"]:
                verify_file(final,part,pl,schema[part["table"]],logical=True)
            reused=True
        else:
            atomic_json(staging/"manifest.json",manifest)
            staging.rename(final)
            reused=False
    atomic_json(config,{"version":VERSION,"fingerprint":key})
    return {"run_fingerprint":key,"profile":profile,"start_ms":start,"end_ms":end,
            "totals":totals,"event_counts":dict(counts),"warmup_rows":warm,"primary_event_counts":dict(primary_counts),
            "prefix_rows":len(prefix),"prefix_sha256":prefix_hash,
            "reference_parity_verified":False,"research_accepted":False,"directory":str(final),"reused":reused}


def read_manifest(directory,key):
    if directory.resolve()!=directory or not directory.is_dir():
        raise ValueError("invalid engine directory")
    path=directory/"manifest.json"
    if path.is_symlink():
        raise ValueError("engine manifest symlink")
    manifest=json.loads(path.read_text())
    ident=manifest["identity"]
    if manifest["fingerprint"]!=key or quality_digest(ident)!=key or ident["schema_version"]!=VERSION or ident["research_accepted"] is not False or ident["reference_parity_verified"] is not False:
        raise ValueError("invalid engine manifest")
    parts=manifest["storage"]["partitions"]
    logical=[{k:v for k,v in p.items() if k not in ("bytes","sha256")} for p in parts]
    if logical!=ident["partitions"]:
        raise ValueError("engine partition identity mismatch")
    names=set()
    last={}
    for p in parts:
        name=p["file"]
        if p["table"] not in ("states","events","pivots","primary_events") or not re.fullmatch(p["table"]+r"/\d{4}-(0[1-9]|1[0-2])\.parquet",name) or name in names:
            raise ValueError("invalid engine partition name")
        if not ident["start_ms"]<p["first_ms"]<=p["last_ms"]<=ident["end_ms"] or p["first_ms"]<=last.get(p["table"],-1) or p["rows"]<=0:
            raise ValueError("invalid engine partition bounds")
        last[p["table"]]=p["last_ms"]
        names.add(name)
    inventory={str(p.relative_to(directory)) for p in directory.rglob("*") if p.is_file()}
    if inventory!=names|{"manifest.json"}:
        raise ValueError("engine partition inventory mismatch")
    totals={k:sum(p["rows"] for p in parts if p["table"]==k) for k in ("states","events","pivots","primary_events")}
    if totals!=ident["totals"] or totals["states"]!=(ident["end_ms"]-ident["start_ms"])//M15:
        raise ValueError("invalid engine manifest accounting")
    return manifest


@lru_cache(maxsize=4)
def _manifest_cached(directory,key,size,mtime):
    return read_manifest(directory,key)


def load(view,config=CONFIG):
    if not Path(config).exists():
        return None
    pointer=json.loads(Path(config).read_text())
    key=pointer["fingerprint"]
    if pointer["version"]!=VERSION or not re.fullmatch(r"[0-9a-f]{64}",key):
        raise ValueError("invalid engine selection")
    directory=root_for(view)/key
    path=directory/"manifest.json"
    stat=path.stat()
    manifest=_manifest_cached(directory,key,stat.st_size,stat.st_mtime_ns)
    ident=manifest["identity"]
    if (ident["engine_id"]!=ENGINE_ID or ident["code_sha256"]!=code_hash() or
        ident["source_sha256"]!=SOURCE_SHA256 or any(ident[k]!=v for k,v in identities(view).items())):
        raise ValueError("engine run does not match code/data")
    return directory,manifest


def project(artifact,start,end,cutoff):
    if artifact is None:
        return {"available":False,"reason":"No full-history candidate run selected"}
    import polars as pl
    directory,manifest=artifact
    ident=manifest["identity"]
    covered=ident["start_ms"]<=cutoff<=ident["end_ms"]
    selected={}
    primary_events={}
    state_found=False
    schema=schemas(pl)
    if covered and cutoff>ident["start_ms"]:
        at=ident["start_ms"]+((cutoff-ident["start_ms"])//M15)*M15
        for p in manifest["storage"]["partitions"]:
            table=p["table"]
            if table=="states" and p["first_ms"]<=at<=p["last_ms"]:
                path=verify_file(directory,p,pl,schema[table])
                rows=pl.scan_parquet(path).filter(pl.col("at_ms")==at).select("trace_json").collect().to_series().to_list()
                if len(rows)!=1:
                    raise ValueError("missing or duplicate as-of state")
                selected[at]=json.loads(rows[0])
                state_found=True
            elif table in ("events","primary_events") and p["last_ms"]>start and p["first_ms"]<=cutoff:
                path=verify_file(directory,p,pl,schema[table])
                rows=(pl.scan_parquet(path).filter((pl.col("at_ms")>start)&(pl.col("at_ms")<=cutoff)&
                        (pl.col("origin_ms")<end)).select("trace_json").collect().to_series().to_list())
                for raw in rows:
                    r=json.loads(raw)
                    if table=="events":
                        selected[r["at_ms"]]=r
                    else:
                        primary_events[r["at_ms"]]=r["primary_event"]
        if at>ident["start_ms"] and not state_found:
            raise ValueError("missing selected state")
    result=project_reference((manifest["fingerprint"],ident),start,end,cutoff,
                             selected_rows=[selected[t] for t in sorted(selected)])
    def wire_level(l,role):
        p=l["point"]
        return {"level_id":f"4h:{role}:{p['origin_ms']}:{l['qualified_at_ms']}",
                "timeframe":"4h","role":role,"price_units":str(p["price_units"]),
                "origin_ms":p["origin_ms"],"source_minute_ms":p["source_minute_ms"],
                "geometry":p["geometry"],"qualified_at_ms":l["qualified_at_ms"],"provenance":l["provenance"]}
    for t,e in sorted(primary_events.items()):
        broken=e["broken"]
        p=broken["point"]
        result["events"].append({"event_id":f"primary4:{t}:{e['kind']}","kind":e["kind"],"timeframe":"4h",
            "direction":"above" if e["direction"]==1 else "below","level_price_units":str(p["price_units"]),
            "origin_ms":p["origin_ms"],"source_minute_ms":p["source_minute_ms"],"geometry":p["geometry"],
            "qualified_at_ms":broken["qualified_at_ms"],"confirmed_at_ms":t,"trigger_open_ms":e["trigger_open_ms"],
            "transition_anchor_ms":e["transition_anchor_ms"],"provenance":broken["provenance"],
            "promoted":wire_level(e["promoted"],"Strong") if e["promoted"] else None,
            "reason":"4H Goal 1 candidate; completed 4H close"})
        if e["promoted"]:
            result["events"][-1]["promoted"]["role"]=("Restored protection" if e["kind"]=="Failed CHoCH" else
                "Strong Low" if e["direction"]==1 else "Strong High")
    result["events"].sort(key=lambda e:(e["confirmed_at_ms"],e["timeframe"]))
    if result["snapshot"]:
        state=selected[at]["primary"]
        side="Bullish" if state["leg"]==1 else "Bearish" if state["leg"]==-1 else "Unresolved"
        label=("Provisional " if state["phase"] else "Confirmed " if state["ready"] else "Priming " if state["leg"] else "")+side
        result["snapshot"]["context_state"]=label+" · "+state["cycle"]
        for name,role in (("weak","Weak High" if state["leg"]==1 else "Weak Low"),
                          ("protected","Protected Low" if state["direction"]==1 else "Protected High"),
                          ("reclaim","Transition reclaim"),("priming","Priming boundary")):
            l=state[name]
            if l is not None:
                result["snapshot"]["levels"].append(wire_level(l,role))
        result["snapshot"]["diagnostics"] += [f"Primary mode: {'hybrid' if ident['primary_settings']['hybrid'] else 'CHoCH-only'}",
            f"Pullback revision: {state['revision']}; anchor: {state['anchor_ms']}",
            f"Structural anchor seen: {state['structural_seen']}; progress: {state['counter_progress']}"]
    return {**result,"engine_id":ENGINE_ID,"initialization_profile":ident["profile"],
            "primary_mode":"hybrid" if ident["primary_settings"]["hybrid"] else "choch_only"}


def main():
    from research_poc.storage.configured import InspectionHistory
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--profile",choices=tuple(PROFILES),default="research_full_candidate")
    parser.add_argument("--tick-units",type=int,required=True)
    parser.add_argument("--end-ms",type=int)
    parser.add_argument("--mode",choices=("hybrid","choch_only"),default="hybrid")
    args=parser.parse_args()
    print(json.dumps(build(InspectionHistory(),Settings(args.tick_units),args.profile,args.end_ms,primary=PrimarySettings(hybrid=args.mode=="hybrid")),indent=2))


if __name__=="__main__":
    main()
