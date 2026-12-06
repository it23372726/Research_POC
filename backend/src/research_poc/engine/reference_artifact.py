"""Local fixed-anchor V12.1.3 15m candidate trace and causal chart projection."""
import argparse
from collections import Counter
from dataclasses import asdict, is_dataclass
from functools import lru_cache
import hashlib
import json
from pathlib import Path
import re

from research_poc.engine.contracts import CompletedCandle, M15
from research_poc.engine.reference15 import Reference15, Settings, START, SOURCE_SHA256
from research_poc.engine.artifacts import inputs, identities
from research_poc.market_data.checkpoint import DEFAULT_CONFIG, atomic_json
from research_poc.market_data.source_quality import quality_digest

ENGINE_ID = "reference15-candidate"
CONFIG = DEFAULT_CONFIG.with_name("reference15.local.json")
END = START + 31*86400000
BASELINE = "8c713e899e1308bb3b58c9e1bcd665f1bceebaf9c6264c75039a41e8b203a511"
EXPECTED_TRACE = "a2c6ba6b2553c763b90aa1516f7e569723761e9a314f0d0332f494f9fb092431"


def encode(value):
    if is_dataclass(value):
        return asdict(value)
    raise TypeError(type(value).__name__)


def trace_bytes(rows):
    return json.dumps(rows, default=encode, sort_keys=True, separators=(",",":"), allow_nan=False).encode()


def trace(rows, settings, end):
    engine = Reference15(settings)
    result = [engine.step(CompletedCandle.from_row("15m", row)) for row in rows]
    if engine.next_open != end:
        raise ValueError("reference trace does not reach requested boundary")
    return result


def code_hash():
    return hashlib.sha256(b"".join(Path(__file__).with_name(name).read_bytes()
                                  for name in ("contracts.py","reference15.py","reference_artifact.py"))).hexdigest()


def root_for(view):
    return view.store.canonical_dir.parents[3]/"reports/reference15"


def build(view, settings, end=END, config=CONFIG):
    if type(end) is not int or not START < end <= min(END,view.store.cutoff) or end%M15:
        raise ValueError("candidate scope is fixed anchor through May 2024")
    rows = inputs(view.store,"15m",START,end)
    result = trace(rows,settings,end)
    prefix_end=min(end,START+7*86400000)
    prefix_count=(prefix_end-START)//M15
    if trace(rows[:prefix_count],settings,prefix_end)!=result[:prefix_count]:
        raise ValueError("reference candidate prefix mismatch")
    content=trace_bytes(result)
    digest=hashlib.sha256(content).hexdigest()
    baseline_check=None
    if view.store.derived_key==BASELINE and settings==Settings(10) and end==END:
        baseline_check=digest==EXPECTED_TRACE
        # Exact independent raw computation is a candidate gate, not Pine parity.
        if not baseline_check:
            raise ValueError("candidate trace differs from independent raw-data run")
    report={"schema_version":1,**identities(view),"engine_id":ENGINE_ID,
            "source_sha256":SOURCE_SHA256,"code_sha256":code_hash(),"settings":asdict(settings),
            "start_ms":START,"end_ms":end,"reference_parity_verified":False,
            "research_accepted":False,"gap_policy":"candidate_fail_on_missing_or_incomplete",
            "trace_sha256":digest,"trace":json.loads(content)}
    key=quality_digest(report)
    root=root_for(view)
    path=root/(key+".json")
    if root.resolve()!=root:
        raise ValueError("reference artifact directory contains symlink")
    if path.exists():
        if path.is_symlink() or quality_digest(json.loads(path.read_text()))!=key:
            raise ValueError("existing reference artifact differs")
    else:
        atomic_json(path,report)
    atomic_json(config,{"version":1,"path":str(path),"fingerprint":key})
    _read.cache_clear()
    return {"run_fingerprint":key,"trace_sha256":digest,"start_ms":START,"end_ms":end,
            "settings":asdict(settings),"candles":len(result),"prefix_verified":prefix_count,
            "raw_baseline_match":baseline_check,"raw_pivots":sum(r["pivot"] is not None for r in result),
            "events":dict(Counter(r["event"].kind for r in result if r["event"])),
            "reference_parity_verified":False,"research_accepted":False}


@lru_cache(maxsize=2)
def _read(path,key,size,mtime_ns):
    report=json.loads(path.read_text())
    if quality_digest(report)!=key or report["schema_version"]!=1:
        raise ValueError("reference artifact fingerprint mismatch")
    return report


def load(view,config=CONFIG):
    if not Path(config).exists():
        return None
    pointer=json.loads(Path(config).read_text())
    key=pointer["fingerprint"]
    if pointer["version"]!=1 or not re.fullmatch(r"[0-9a-f]{64}",key):
        raise ValueError("invalid reference pointer")
    path=Path(pointer["path"])
    if path.resolve()!=path or path.parent!=root_for(view) or path.name!=key+".json":
        raise ValueError("invalid reference artifact path")
    stat=path.stat()
    report=_read(path,key,stat.st_size,stat.st_mtime_ns)
    if (report["source_sha256"]!=SOURCE_SHA256 or report["code_sha256"]!=code_hash() or
            report["engine_id"]!=ENGINE_ID or any(report[k]!=v for k,v in identities(view).items())):
        raise ValueError("reference artifact code/data mismatch")
    return key,report


def level(p,role):
    return {"level_id":f"15m:{role}:{p['wick']['bar_ms']}:{p['qualified_bar_ms']}",
            "timeframe":"15m","role":role,"price_units":str(p["wick"]["units"]),
            "origin_ms":p["wick"]["bar_ms"],"source_minute_ms":p["wick"]["minute_ms"],
            "qualified_at_ms":p["qualified_bar_ms"]+M15,"provenance":p["provenance"]}


def project(artifact,start,end,cutoff, *, selected_rows=None):
    if artifact is None:
        return {"available":False,"reason":"No local 15M reference candidate run selected"}
    key,report=artifact
    covered=report["start_ms"]<=cutoff<=report["end_ms"]
    count=(cutoff-report["start_ms"])//M15 if covered else 0
    eligible=(report["trace"][:count] if selected_rows is None else selected_rows) if covered else []
    events=[]
    for r in eligible:
        e=r["event"]
        if e is None:
            continue
        p=e["broken"]
        if not (start<r["at_ms"]<=cutoff and p["wick"]["bar_ms"]<end):
            continue
        promoted=level(e["promoted"],"Strong "+("High" if e["promoted"]["side"]==1 else "Low")) if e["promoted"] else None
        events.append({"event_id":f"ref15:{r['at_ms']}:{e['kind']}","kind":e["kind"],
                       "timeframe":"15m","direction":"above" if e["direction"]==1 else "below",
                       "level_price_units":str(p["wick"]["units"]),"origin_ms":p["wick"]["bar_ms"],
                       "source_minute_ms":p["wick"]["minute_ms"],
                       "qualified_at_ms":p["qualified_bar_ms"]+M15,
                       "confirmed_at_ms":r["at_ms"],"trigger_open_ms":e["trigger_bar_ms"],
                       "promoted":promoted,"provenance":p["provenance"],
                       "transition_anchor_ms":e["transition_anchor_ms"],
                       "reason":"V12.1.3 15M candidate; pre-bar structural state, close-only confirmation"})
    state=None
    if eligible:
        r=eligible[-1]
        direction="Bullish" if r["direction"]==1 else "Bearish"
        label=("Warming" if not r["ready"] else "Provisional "+("bullish" if r["phase"]==1 else "bearish")+" transition"
               if r["phase"] else "Bootstrap / unresolved" if not r["direction"] else
               direction+(" confirmed" if r["confirmed"] else " priming"))
        levels=[level(p,role+" "+("High" if p["side"]==1 else "Low"))
                for role,group in (("Weak",r["weak"]),("Strong",r["protected"])) for p in group.values()]
        notes=["Candidate only; no TradingView event parity certification",
               f"Prior noise: {r['noise_before']}; prior ATR15: {r['atr15_before']}",
               f"Prior 4H volatility: {r['vol4_before']}; structure scale: {r['structure_scale']}",
               f"Evidence bull/bear: {r['evidence']['bull']:.3f}/{r['evidence']['bear']:.3f}"]
        state={"at_ms":r["at_ms"],"decision_state":label,"context_state":"4H structure not implemented",
               "levels":levels,"diagnostics":notes}
    return {"available":True,"engine_id":ENGINE_ID,"run_fingerprint":key,"diagnostic_only":False,
            "reference_parity_verified":False,"research_accepted":False,
            "canonical_fingerprint":report["canonical_fingerprint"],"derived_fingerprint":report["derived_fingerprint"],
            "quality_fingerprint":report["quality_fingerprint"],"start_ms":report["start_ms"],
            "end_ms":report["end_ms"],"as_of_ms":cutoff,"in_range":covered,"snapshot":state,"events":events,
            "tick_units":report["settings"]["tick_units"]}


def main():
    from research_poc.storage.configured import InspectionHistory
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--tick-units",type=int,required=True)
    parser.add_argument("--end-ms",type=int,default=END)
    args=parser.parse_args()
    print(json.dumps(build(InspectionHistory(),Settings(args.tick_units),args.end_ms),indent=2))


if __name__=="__main__":
    main()
