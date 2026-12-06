"""Read-only audit of the selected combined candidate. Not Pine parity certification."""
import argparse
from collections import Counter
import json
from datetime import datetime, timezone

from research_poc.engine.contracts import M15,H4
from research_poc.engine.primary_export import load,schemas,verify_file,records


def utc(t):
    return datetime.fromtimestamp(t/1000,timezone.utc).isoformat() if t is not None else None


def boundary_findings(previous,trace,row,settings,primary_settings):
    """Inspect persisted pre-final and post-final states, without executing engine."""
    t=row["at_ms"]
    before=previous["primary"] if previous else None
    after=trace["primary"]
    event=trace["primary_event"]
    issues=[]
    if event and t%H4:
        issues.append("event_off_4h_boundary")
    if not before or t%H4:
        return issues
    vol=trace["vol4_before"]
    if vol is None:
        if event:
            issues.append("event_without_prior_volatility")
        return issues
    tick=settings["tick_units"]/100
    buffer=max(tick,primary_settings["break_k"]*max(tick,vol))
    close=row["close_price_units"]
    def broke(level,side):
        return level is not None and side*(close-level["point"]["price_units"])/100>buffer
    if event:
        kind=event["kind"]
        d=event["direction"]
        if event["at_ms"]!=t or event["trigger_open_ms"]!=t-H4:
            issues.append("incorrect_event_boundary")
        target=event["broken"]
        side=-d if kind=="Failed CHoCH" else d
        if not broke(target,side):
            issues.append("close_did_not_break_target_buffer")
        if kind=="BOS":
            if before["weak"]!=target or before["leg"]!=d or target["qualified_at_ms"]>t-M15:
                issues.append("bos_target_not_in_pre_final_state")
            if target["provenance"]!="qualified_pullback_weak":
                issues.append("bos_without_qualified_weak")
            if event["promoted"]["provenance"]!="bos_strong":
                issues.append("incorrect_bos_provenance")
            if after["protected"]!=event["promoted"]:
                issues.append("bos_promoted_level_not_active")
            if before["pullback"] is not None:
                p=before["pullback"]["point"]
                final_price=row["low_price_units"] if d==1 else row["high_price_units"]
                final_source=row["low_source_ms"] if d==1 else row["high_source_ms"]
                expected=p if -d*p["price_units"]>=-d*final_price else {
                    "price_units":final_price,"origin_ms":t-M15,
                    "source_minute_ms":final_source,"geometry":"observed_wick"}
                if event["promoted"]["point"]!=expected:
                    issues.append("bos_origin_differs_from_pre_final_plus_final_wick")
        elif kind=="CHoCH":
            if before["protected"]!=target or before["phase"]!=0 or d!=-before["direction"]:
                issues.append("choch_without_prior_protection")
        elif kind=="Failed CHoCH":
            if before["reclaim"]!=target or before["phase"]!=d:
                issues.append("failed_choch_without_prior_transition")
            if event["promoted"]["provenance"]!="failed_choch_reclaim":
                issues.append("incorrect_failed_choch_provenance")
    else:
        # Conservative missed-break check: the same qualified target survives
        # both sides of the final slot, with no higher-priority event emitted.
        if (before["weak"] is not None and before["weak"]==after["weak"]
            and before["leg"]==after["leg"] and after["cycle"] in ("pullback","recovery")
            and after["pullback"] is not None and broke(after["weak"],after["leg"])):
            issues.append("surviving_eligible_weak_not_confirmed")
        if before["protected"] is not None and before["protected"]==after["protected"] and before["phase"]==0 and broke(before["protected"],-before["direction"]):
            issues.append("surviving_protection_broken_without_choch")
        if before["reclaim"] is not None and before["reclaim"]==after["reclaim"] and before["phase"] and broke(before["reclaim"],-before["phase"]):
            issues.append("surviving_reclaim_broken_without_failed_choch")
    return issues


def audit(artifact):
    import polars as pl
    directory,manifest=artifact
    ident=manifest["identity"]
    schema=schemas(pl)
    totals=Counter()
    issues=Counter()
    examples={}
    cycle_rows=Counter()
    event_counts=Counter()
    provenance_rows=Counter()
    first={}
    annual={}
    longest={}
    episode=None
    previous=None
    primary_ledger={}
    trace_events={}
    partition_count=0
    def flag(kind,t):
        issues[kind]+=1
        if len(examples.setdefault(kind,[]))<10:
            examples[kind].append(utc(t))
    def finish_episode():
        if episode:
            label,start,end=episode
            n=(end-start)//M15+1
            if n>longest.get(label,{}).get("rows",0):
                longest[label]={"rows":n,"days":n*M15/86400000,"first_utc":utc(start),"last_utc":utc(end)}
    for part in manifest["storage"]["partitions"]:
        table=part["table"]
        path=verify_file(directory,part,pl,schema[table],logical=True)
        partition_count+=1
        totals[table]+=part["rows"]
        if table=="primary_events":
            for row in pl.read_parquet(path).iter_rows(named=True):
                t=row["at_ms"]
                if t in primary_ledger:
                    flag("duplicate_primary_event",t)
                primary_ledger[t]=row
        if table!="states":
            continue
        for row in pl.read_parquet(path).iter_rows(named=True):
            t=row["at_ms"]
            tr=json.loads(row["trace_json"])
            if t!=(previous["at_ms"]+M15 if previous else ident["start_ms"]+M15):
                flag("state_grid_discontinuity",t)
            p=tr["primary"]
            event=tr["primary_event"]
            cycle_rows[p["cycle"]]+=1
            if p["leg"]:
                first.setdefault("priming",t)
            if p["weak"]:
                first.setdefault("qualified_weak",t)
            if p["ready"]:
                first.setdefault("primary_ready",t)
            if p["protected"]:
                provenance_rows[p["protected"]["provenance"]]+=1
            phase="transition" if p["phase"] else "confirmed" if p["ready"] else "priming" if p["leg"] else "unresolved"
            label=phase+"/"+p["cycle"]
            if episode and episode[0]==label:
                episode=(label,episode[1],t)
            else:
                finish_episode()
                episode=(label,t,t)
            for name in ("weak","protected","priming","reclaim"):
                level=p[name]
                if level is None:
                    continue
                point=level["point"]
                if not point["origin_ms"]<level["qualified_at_ms"]<=t:
                    flag("invalid_level_availability",t)
                if point["geometry"]=="close_seed":
                    if point["source_minute_ms"] is not None:
                        flag("close_seed_claims_wick",t)
                elif point["geometry"]!="observed_wick" or point["source_minute_ms"] is None or not point["origin_ms"]<=point["source_minute_ms"]<point["origin_ms"]+M15:
                    flag("invalid_level_wick_provenance",t)
            for kind in boundary_findings(previous,tr,row,ident["settings"],ident["primary_settings"]):
                flag(kind,t)
            if event:
                kind=event["kind"]
                event_counts[kind]+=1
                first.setdefault(kind,t)
                year=utc(t)[:4]
                annual.setdefault(year,Counter())[kind]+=1
                # Exact trace-to-ledger equality, not independent algorithm evidence.
                _,_,_,expected=records({**row,"available_at_ms":t},tr)
                trace_events[t]=expected
            previous=tr
    finish_episode()
    if not previous or previous["at_ms"]!=ident["end_ms"]:
        flag("state_grid_end_mismatch",ident["end_ms"])
    for t in sorted(set(primary_ledger)|set(trace_events)):
        if primary_ledger.get(t)!=trace_events.get(t):
            flag("primary_ledger_trace_mismatch",t)
    if dict(event_counts)!=ident["primary_event_counts"]:
        flag("primary_event_count_mismatch",ident["end_ms"])
    for name,n in ident["totals"].items():
        if totals[name]!=n:
            flag("table_count_mismatch",ident["end_ms"])
    return {"run_fingerprint":manifest["fingerprint"],"profile":ident["profile"],
            "primary_settings":ident["primary_settings"],"partitions_verified":partition_count,
            "totals":dict(totals),"primary_event_counts":dict(event_counts),
            "first_utc":{k:utc(v) for k,v in first.items()},
            "days_to_first_bos":(first["BOS"]-ident["start_ms"])/86400000 if "BOS" in first else None,
            "annual_primary_events":{k:dict(v) for k,v in sorted(annual.items())},
            "cycle_rows":dict(cycle_rows),"longest_phase_cycle_episodes":longest,
            "protection_provenance_rows":dict(provenance_rows),"findings":dict(issues),"examples_utc":examples,
            "audit_pass":not issues,"reference_parity_verified":False,"research_accepted":False,
            "scope":"Persisted candidate consistency and conservative first-eligible-break audit; not full algorithm parity."}


def main():
    from research_poc.storage.configured import InspectionHistory
    parser=argparse.ArgumentParser(description=__doc__)
    parser.parse_args()
    artifact=load(InspectionHistory())
    if artifact is None:
        raise SystemExit("No combined artifact selected")
    result=audit(artifact)
    print(json.dumps(result,indent=2))
    if not result["audit_pass"]:
        raise SystemExit(1)


if __name__=="__main__":
    main()
