"""Controlled comparison of existing Primary modes; no new engine or dataset.

Read selected combined artifact, replay both modes on identical inputs, verify
selected trace byte-for-byte, and attribute persistent hybrid candidate waits.
No selection writes and no model/strategy features.
"""
from collections import Counter
from dataclasses import asdict, replace
from datetime import datetime, timezone
import hashlib
import json
import sys

from research_poc.engine.contracts import CompletedCandle, M15, H4
from research_poc.engine.primary4 import CombinedCandidate, PrimarySettings
from research_poc.engine.reference15 import Settings
from research_poc.engine.primary_export import load, schemas, verify_file, input_rows, json_line
from research_poc.engine.reference_artifact import trace_bytes


def utc(t):
    return datetime.fromtimestamp(t/1000,timezone.utc).isoformat() if t is not None else None


def candidate_wait(trace, settings, primary):
    """Failed gates on a bar ending in a live hybrid candidate, not all pullbacks.

    The first candidate bar cannot qualify by the subsequent-bar branch. On
    other surviving candidate bars, use the pre-external evidence actually
    supplied to on15. No inference from post-reset shared evidence.
    """
    p=trace["primary"]
    if not primary.hybrid or p["cycle"]!="candidate":
        return None
    t=trace["at_ms"]-M15
    if t==p["candidate_start_ms"]:
        return ("candidate_creation_bar",)
    d=p["leg"]
    if d not in (-1,1) or p["candidate"] is None or p["pullback"] is None:
        raise ValueError("invalid live candidate")
    depth=d*(p["candidate"]["close_units"]-p["pullback"]["close_units"])/100
    evidence=trace["evidence"]["bear" if d==1 else "bull"]
    e=trace["event"]
    bos=bool(e and e["kind"]=="BOS" and e["direction"]==-d and
             e["trigger_bar_ms"]>p["candidate_start_ms"])
    failed=[]
    if not p["structural_seen"]:
        failed.append("opposite_choch_anchor")
    if depth<max(primary.candidate_depth,primary.confirmed_depth)*p["candidate_scale"]:
        failed.append("macro_depth")
    if evidence<max(settings.candidate_evidence,settings.confirm_evidence):
        failed.append("directional_evidence")
    if p["counter_progress"]<2 and not bos:
        failed.append("progress_or_bos_support")
    return tuple(failed) or ("all_gates_met_but_candidate_remains",)


def event_signature(e):
    if e is None:
        return None
    return json_line(e)


class Summary:
    def __init__(self,settings,primary,start):
        self.settings=settings
        self.primary=primary
        self.start=start
        self.rows=0
        self.cycles=Counter()
        self.phases=Counter()
        self.events=Counter()
        self.internal=Counter()
        self.gates=Counter()
        self.masks=Counter()
        self.first={}
        self.annual={}
        self.longest={}
        self.protection=Counter()
        self.transitions=Counter()
        self.previous=None
        self.episode_start=None
        self.last_t=start
        self.priming_resets=0
        self.pivots=0
        self.internal_hash=hashlib.sha256()

    def finish_episode(self):
        if self.previous is not None:
            n=(self.last_t-self.episode_start)//M15+1
            old=self.longest.get(self.previous,{}).get("rows",0)
            if n>old:
                self.longest[self.previous]={"rows":n,"days":n*M15/86400000,
                    "start_utc":utc(self.episode_start),"last_utc":utc(self.last_t)}

    def accept(self,tr):
        t=tr["at_ms"]
        if t!=self.last_t+M15:
            raise ValueError("nonconsecutive comparison trace")
        p=tr["primary"]
        self.rows+=1
        self.cycles[p["cycle"]]+=1
        phase="transition" if p["phase"] else "confirmed" if p["ready"] else "priming" if p["leg"] else "unresolved"
        self.phases[phase]+=1
        label=phase+"/"+p["cycle"]
        if self.previous!=label:
            self.finish_episode()
            if self.previous is not None:
                self.transitions[self.previous+" -> "+label]+=1
                if self.previous.startswith("priming/") and phase=="unresolved":
                    self.priming_resets+=1
            self.previous=label
            self.episode_start=t
        self.last_t=t
        if p["leg"]:
            self.first.setdefault("priming",t)
        if p["weak"]:
            self.first.setdefault("qualified_weak",t)
        if p["ready"]:
            self.first.setdefault("ready",t)
        if p["protected"]:
            self.protection[p["protected"]["provenance"]]+=1
        e=tr["primary_event"]
        if e:
            if t%H4:
                raise ValueError("primary event off completed 4h boundary")
            self.events[e["kind"]]+=1
            self.first.setdefault(e["kind"],t)
            self.annual.setdefault(utc(t)[:4],Counter())[e["kind"]]+=1
        e=tr["event"]
        if e:
            self.internal[e["kind"]]+=1
        if tr["pivot"]:
            self.pivots+=1
        # Includes both event and pivot payloads, even on no-event bars.
        # Excludes shared directional evidence (which is mode-dependent).
        self.internal_hash.update(json_line({"at_ms":t,"event":e,"pivot":tr["pivot"],
            "direction":tr["direction"],"phase":tr["phase"],"confirmed":tr["confirmed"],
            "weak":tr["weak"],"protected":tr["protected"]}).encode()+b"\n")
        waits=candidate_wait(tr,self.settings,self.primary)
        if waits:
            self.gates.update(waits)
            self.masks[" + ".join(waits)]+=1

    def result(self):
        self.finish_episode()
        return {"rows":self.rows,"primary_event_counts":dict(self.events),
            "internal_event_counts":dict(self.internal),"raw_pivots":self.pivots,
            "internal_structure_sha256":self.internal_hash.hexdigest(),
            "cycle_rows":dict(self.cycles),"phase_rows":dict(self.phases),
            "longest_episodes":self.longest,"cycle_transitions":dict(self.transitions),
            "priming_resets":self.priming_resets,
            "first_utc":{k:utc(t) for k,t in self.first.items()},
            "days_to_first_bos":(self.first["BOS"]-self.start)/86400000 if "BOS" in self.first else None,
            "annual_events":{k:dict(v) for k,v in sorted(self.annual.items())},
            "protection_rows":dict(self.protection),
            "candidate_wait_gate_rows_nonexclusive":dict(self.gates),
            "candidate_wait_gate_combinations":dict(self.masks)}


def persisted_traces(artifact):
    import polars as pl
    directory,manifest=artifact
    schema=schemas(pl)["states"]
    for part in manifest["storage"]["partitions"]:
        if part["table"]!="states":
            continue
        path=verify_file(directory,part,pl,schema,logical=True)
        for row in pl.read_parquet(path,columns=["at_ms","trace_json"]).iter_rows(named=True):
            yield row["at_ms"],row["trace_json"]


def compare(rows,expected,settings,primary,start,end):
    modes={"hybrid":replace(primary,hybrid=True),"choch_only":replace(primary,hybrid=False)}
    selected="hybrid" if primary.hybrid else "choch_only"
    engines={k:CombinedCandidate(settings,v,start_ms=start) for k,v in modes.items()}
    summaries={k:Summary(settings,v,start) for k,v in modes.items()}
    overlap=Counter()
    state_disagreements=Counter()
    first_difference={}
    expected=iter(expected)
    for row in rows:
        bar=CompletedCandle.from_row("15m",row)
        traces={k:json.loads(trace_bytes(e.step(bar))) for k,e in engines.items()}
        t=bar.available_at_ms
        old=next(expected,None)
        if old is None or old!=(t,json_line(traces[selected])):
            raise ValueError(f"selected persisted trace differs at {utc(t)}")
        for k,tr in traces.items():
            summaries[k].accept(tr)
        a,b=traces["hybrid"],traces["choch_only"]
        for field in ("direction","phase","ready","cycle","weak","protected"):
            if a["primary"][field]!=b["primary"][field]:
                state_disagreements[field]+=1
                first_difference.setdefault(field,utc(t))
        x,y=a["primary_event"],b["primary_event"]
        if x or y:
            if x is None:
                overlap["choch_only_event"]+=1
            elif y is None:
                overlap["hybrid_only_event"]+=1
            elif event_signature(x)==event_signature(y):
                overlap["exact_same_event"]+=1
            else:
                overlap["same_boundary_different_event"]+=1
        if summaries[selected].rows%48000==0:
            print(f"Compared {summaries[selected].rows} decision slots",file=sys.stderr,flush=True)
    if next(expected,None) is not None or any(e.internal.next_open!=end for e in engines.values()):
        raise ValueError("comparison coverage mismatch")
    if summaries[selected].rows!=(end-start)//M15:
        raise ValueError("comparison slot count mismatch")
    result={k:v.result() for k,v in summaries.items()}
    return {"selected_mode":selected,"selected_trace_exact_match":True,
        "start_utc":utc(start),"end_utc":utc(end),"settings":asdict(settings),
        "primary_settings_except_mode":{k:v for k,v in asdict(primary).items() if k!="hybrid"},
        "modes":result,"event_boundary_overlap":dict(overlap),
        "primary_state_disagreement_rows":dict(state_disagreements),
        "first_state_difference_utc":first_difference,
        "internal_structure_identical":result["hybrid"]["internal_structure_sha256"]==result["choch_only"]["internal_structure_sha256"],
        "reference_parity_verified":False,"research_accepted":False}


def main():
    from research_poc.storage.configured import InspectionHistory
    view=InspectionHistory()
    artifact=load(view)
    if artifact is None:
        raise SystemExit("No selected combined artifact")
    ident=artifact[1]["identity"]
    start,end=ident["start_ms"],ident["end_ms"]
    result=compare(input_rows(view.store,start,end),persisted_traces(artifact),
                   Settings(**ident["settings"]),PrimarySettings(**ident["primary_settings"]),start,end)
    print(json.dumps({"selected_run_fingerprint":artifact[1]["fingerprint"],**result},indent=2))


if __name__=="__main__":
    main()
