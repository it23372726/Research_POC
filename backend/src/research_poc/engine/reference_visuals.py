"""Reference drawing projection of immutable combined candidate artifacts.

Does not execute or modify the SMC engine. Historical lines reconstructed from
post-decision snapshots; same-slot transient visual operations are not recorded.
"""
from bisect import bisect_right
from functools import lru_cache
import hashlib
import json
from pathlib import Path

from research_poc.engine.contracts import M15
from research_poc.engine.primary_export import schemas, verify_file, load, CONFIG
from research_poc.market_data.checkpoint import atomic_json
from research_poc.market_data.source_quality import quality_digest

VERSION=1
LEVELS=("weak","protected","reclaim")
FIELDS=("price_units","origin_ms","qualified_at_ms","provenance")


def line_levels(row):
    """Pine weak/protected/transition visual channels; priming is dashboard only."""
    out={}
    for name in LEVELS:
        prefix="primary_"+name+"_"
        price=row[prefix+"price_units"]
        if price is None:
            continue
        side=(row["primary_leg"] if name=="weak" else -row["primary_direction"]
              if name=="protected" else -row["primary_phase"])
        if side not in (-1,1):
            raise ValueError("visual level has no directional side")
        role="weak" if name=="weak" else "strong" if name=="protected" else "transition"
        suffix="High" if side==1 else "Low"
        label=("4H Weak " if role=="weak" else "4H Strong " if role=="strong"
               else "4H Transition Reclaim ")+suffix
        out[name]={"kind":"line","role":role,"side":side,"label":label,
                   "origin_ms":row[prefix+"origin_ms"],"price_units":str(price),
                   "qualified_at_ms":row[prefix+"qualified_at_ms"],
                   "provenance":row[prefix+"provenance"]}
    return out


def timeline(rows,start,end):
    active={}
    lines=[]
    ready_since=None
    resets=[]
    previous_ready=False
    previous_leg=0
    last=start
    for row in rows:
        t=row["at_ms"]
        if t!=last+M15:
            raise ValueError("visual state grid discontinuity")
        last=t
        if row["primary_ready"] and ready_since is None:
            ready_since=t
        if previous_leg and not previous_ready and not row["primary_leg"]:
            resets.append(t)
        previous_leg=row["primary_leg"]
        previous_ready=row["primary_ready"]
        current=line_levels(row)
        for name,old in list(active.items()):
            if current.get(name)!={k:v for k,v in old.items() if k!="available_at_ms"}:
                lines.append({**old,"end_ms":t})
                del active[name]
        for name,new in current.items():
            if not new["origin_ms"]<new["qualified_at_ms"]<=t:
                raise ValueError("invalid visual level chronology")
            if name not in active:
                # Use the first observed state, not a backdated qualification.
                active[name]={**new,"available_at_ms":t}
    if last!=end:
        raise ValueError("visual state grid end mismatch")
    lines.extend({**x,"end_ms":None} for x in active.values())
    return {"lines":lines,"ready_since_ms":ready_since,"priming_resets":resets}


def pivot_labels(events):
    """Pine f_draw_confirmed_pivot, source 800–818, BOS and failed reclaim calls."""
    last={}
    labels=[]
    prev=-1
    for e in events:
        t=e["at_ms"]
        if t<=prev:
            raise ValueError("unordered Primary event ledger")
        prev=t
        if e["kind"] not in ("BOS","Failed CHoCH"):
            continue
        direction=e["direction"]
        if direction not in (-1,1):
            raise ValueError("invalid pivot side")
        points=[]
        if e["kind"]=="BOS":
            points.append((direction,e["level_price_units"],e["origin_ms"],"weak",e["provenance"]))
            side=-direction
        else:
            # Failed attempted bullish transition restores a Strong High.
            side=direction
        points.append((side,e["promoted_price_units"],e["promoted_origin_ms"],"strong",e["promoted_provenance"]))
        for side,price,origin,role,provenance in points:
            if type(price) is not int or type(origin) is not int or origin>=t:
                raise ValueError("invalid confirmed pivot geometry")
            cls=("H" if side==1 else "L") if side not in last else (
                ("HH" if price>last[side] else "LH") if side==1 else
                ("HL" if price>last[side] else "LL"))
            last[side]=price
            labels.append({"kind":"pivot","role":role,"side":side,"label":"4H "+cls+" "+role.title(),
                           "origin_ms":origin,"available_at_ms":t,"price_units":str(price),
                           "provenance":provenance,"end_ms":None})
    return labels


def code_hash():
    return hashlib.sha256(Path(__file__).read_bytes()).hexdigest()


def index_path(artifact):
    directory,manifest=artifact
    root=directory.parent.parent/"smc_visuals"
    return root/(manifest["fingerprint"]+"-"+code_hash()+".json")


def scan(artifact,table,columns):
    import polars as pl
    directory,manifest=artifact
    schema=schemas(pl)[table]
    for part in manifest["storage"]["partitions"]:
        if part["table"]==table:
            path=verify_file(directory,part,pl,schema)
            yield from pl.read_parquet(path,columns=columns).iter_rows(named=True)


def build_index(artifact):
    _,manifest=artifact
    ident=manifest["identity"]
    state_cols=["at_ms","primary_ready","primary_direction","primary_phase","primary_leg"]+[
        "primary_"+n+"_"+f for n in LEVELS for f in FIELDS]
    event_cols=["at_ms","kind","direction","level_price_units","origin_ms","provenance",
                "promoted_price_units","promoted_origin_ms","promoted_provenance"]
    data=timeline(scan(artifact,"states",state_cols),ident["start_ms"],ident["end_ms"])
    data["pivots"]=pivot_labels(scan(artifact,"primary_events",event_cols))
    data["internal_failed"]=[r["at_ms"] for r in scan(artifact,"events",["at_ms","kind"])
                             if r["kind"]=="Failed CHoCH"]
    payload={"version":VERSION,"run_fingerprint":manifest["fingerprint"],"code_sha256":code_hash(),**data}
    path=index_path(artifact)
    if path.parent.resolve()!=path.parent or path.is_symlink():
        raise ValueError("unsafe visual index path")
    wrapper={"fingerprint":quality_digest(payload),"identity":payload}
    if path.exists():
        if json.loads(path.read_text())!=wrapper:
            raise ValueError("existing visual index differs")
    else:
        atomic_json(path,wrapper)
    return {"run_fingerprint":manifest["fingerprint"],"visual_index_fingerprint":wrapper["fingerprint"],
            "lines":len(data["lines"]),"pivot_labels":len(data["pivots"]),"path":str(path)}


@lru_cache(maxsize=4)
def read_index(path,size,mtime,key,code):
    wrapper=json.loads(path.read_text())
    p=wrapper["identity"]
    if (quality_digest(p)!=wrapper["fingerprint"] or p["version"]!=VERSION or
        p["run_fingerprint"]!=key or p["code_sha256"]!=code):
        raise ValueError("invalid visual index")
    return p


def get_index(artifact):
    path=index_path(artifact)
    if not path.exists():
        return None
    if path.resolve()!=path:
        raise ValueError("unsafe visual index")
    stat=path.stat()
    return read_index(path,stat.st_size,stat.st_mtime_ns,artifact[1]["fingerprint"],code_hash())


def as_of(index,start,end,cutoff):
    """Never expose a future pivot or future level retirement."""
    lines=[]
    for line in index["lines"]:
        if line["available_at_ms"]>cutoff:
            continue
        stop=min(cutoff,line["end_ms"] if line["end_ms"] is not None else cutoff)
        if line["origin_ms"]<end and stop>=start:
            lines.append({**line,"end_ms":stop,
                "active":line["end_ms"] is None or line["end_ms"]>cutoff})
    pivots=[p for p in index["pivots"] if p["available_at_ms"]<=cutoff and start<=p["origin_ms"]<end]
    def latest(key):
        a=index[key]
        n=bisect_right(a,cutoff)
        return a[n-1] if n else None
    ready=index["ready_since_ms"]
    return {"lines":lines,"pivots":pivots,"ready_since_ms":ready if ready is not None and ready<=cutoff else None,
            "last_priming_reset_ms":latest("priming_resets"),"last_internal_failed_ms":latest("internal_failed")}


def snapshot_trace(artifact,t):
    import polars as pl
    directory,manifest=artifact
    schema=schemas(pl)["states"]
    for part in manifest["storage"]["partitions"]:
        if part["table"]=="states" and part["first_ms"]<=t<=part["last_ms"]:
            path=verify_file(directory,part,pl,schema)
            rows=pl.scan_parquet(path).filter(pl.col("at_ms")==t).select("trace_json").collect().to_series().to_list()
            if len(rows)!=1:
                raise ValueError("missing visual state")
            return json.loads(rows[0])
    raise ValueError("missing visual state partition")


def developing_label(trace):
    p=trace["primary"]
    d=p["leg"]
    if d not in (-1,1):
        return None
    mapping={"impulse":("impulse","Developing",d),"candidate":("candidate","Candidate Weak",d),
             "recovery":("pullback","Candidate Strong",-d)}
    if p["cycle"] not in mapping:
        return None
    name,label,side=mapping[p["cycle"]]
    g=p[name]
    if g is None:
        return None
    point=g["point"]
    if point["origin_ms"]>trace["at_ms"]:
        raise ValueError("future developing geometry")
    return {"kind":"candidate","role":"candidate","side":side,
            "label":label+(" High" if side==1 else " Low"),"origin_ms":point["origin_ms"],
            "available_at_ms":trace["at_ms"],"price_units":str(point["price_units"]),
            "provenance":point["geometry"],"end_ms":None}


def dashboard(trace,identity,history):
    p=trace["primary"]
    def direction(d):
        return "Bullish" if d==1 else "Bearish" if d==-1 else "Unresolved"
    def price(level):
        return str(level["point"]["price_units"]) if level else None
    return {"ready":p["ready"],"ready_since_ms":history["ready_since_ms"],
        "direction":direction(p["direction"]),"phase":("Provisional "+direction(p["phase"]) if p["phase"] else "Normal"),
        "priming_direction":direction(p["leg"]) if not p["ready"] else None,
        "cycle":p["cycle"],"priming_price_units":price(p["priming"]),
        "last_priming_reset_ms":history["last_priming_reset_ms"],"weak_price_units":price(p["weak"]),
        "candidate_strong_price_units":price(p["pullback"]) if p["cycle"]=="recovery" else None,
        "protected_price_units":price(p["protected"]),"protected_provenance":p["protected"]["provenance"] if p["protected"] else None,
        "evidence_bull":trace["shared_evidence_after"]["bull"],"evidence_bear":trace["shared_evidence_after"]["bear"],
        "prior_structure_scale":trace["structure_scale"],"prior_vol4":trace["vol4_before"],
        "last_internal_failed_ms":history["last_internal_failed_ms"],"anchor_ms":p["anchor_ms"],
        "structural_seen":p["structural_seen"],"progress":p["counter_progress"],"revision":p["revision"],
        "processed":(trace["at_ms"]-identity["start_ms"])//M15,
        "first_open_ms":identity["start_ms"],"last_open_ms":trace["at_ms"]-M15}


def project_visuals(artifact,result,start,end,cutoff):
    index=get_index(artifact)
    if index is None:
        return None
    if not result["in_range"] or result["snapshot"] is None:
        return {"lines":[],"pivots":[],"candidate":None,"dashboard":None}
    t=result["snapshot"]["at_ms"]
    history=as_of(index,start,end,t)
    tr=snapshot_trace(artifact,t)
    return {**history,"candidate":developing_label(tr),"dashboard":dashboard(tr,artifact[1]["identity"],history)}


def main():
    from research_poc.storage.configured import InspectionHistory
    from research_poc.engine.parity_workspace import PINE_CONFIG
    view=InspectionHistory()
    for config in (CONFIG,PINE_CONFIG):
        artifact=load(view,config)
        if artifact is None:
            raise SystemExit("Missing combined run: "+str(config))
        print(json.dumps(build_index(artifact),indent=2))


if __name__=="__main__":
    main()
