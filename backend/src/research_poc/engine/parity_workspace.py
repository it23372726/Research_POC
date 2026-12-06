"""Matched-anchor comparison runs. Presentation/selection only; no algorithm changes."""
import argparse
from dataclasses import asdict
from datetime import datetime, timezone
import json

from research_poc.engine.contracts import H4, M15
from research_poc.engine.reference15 import Settings, START
from research_poc.engine.primary4 import PrimarySettings
from research_poc.engine.primary_export import CONFIG, build, load, project

PINE_CONFIG=CONFIG.with_name("primary_pine.local.json")
PINE_ID="reference15-pine"
FULL_ID="reference15-primary4"


def utc(t):
    return datetime.fromtimestamp(t/1000,timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")


def run_projection(view,engine_id,start,end,cutoff, *, visuals=False):
    if engine_id not in (PINE_ID,FULL_ID):
        raise ValueError("unknown combined run selector")
    artifact=load(view,PINE_CONFIG if engine_id==PINE_ID else CONFIG)
    if artifact is None:
        return {"available":False,"reason":"Build the fixed-anchor comparison run first" if engine_id==PINE_ID
                else "No selected combined run"}
    ident=artifact[1]["identity"]
    if engine_id==PINE_ID and (ident["profile"]!="pine_reference" or ident["start_ms"]!=START):
        raise ValueError("comparison selector requires exact Pine initialization")
    result=project(artifact,start,end,cutoff)
    if visuals:
        from research_poc.engine.reference_visuals import project_visuals
        result["reference_visuals"]=project_visuals(artifact,result,start,end,cutoff)
    return {**result,"engine_id":engine_id,"settings":ident["settings"],
            "primary_settings":ident["primary_settings"],"reference_source_sha256":ident["source_sha256"]}


def event_line_origin(event):
    origin=event["origin_ms"]
    return origin-origin%H4 if event["timeframe"]=="4h" else origin


def comparison_cases(result):
    """First event of each visible type/timeframe, ordered by availability."""
    seen=set()
    cases=[]
    for e in sorted(result["events"],key=lambda e:(e["confirmed_at_ms"],e["timeframe"])):
        key=(e["timeframe"],e["kind"])
        if key in seen or e["kind"] not in ("BOS","CHoCH","Failed CHoCH"):
            continue
        seen.add(key)
        t=e["confirmed_at_ms"]
        cases.append({"timeframe":e["timeframe"],"kind":e["kind"],"direction":e["direction"],
                      "price_units":e["level_price_units"],"price_usdt":f"{int(e['level_price_units'])//100}.{int(e['level_price_units'])%100:02d}",
                      "source_bar_utc":utc(e["origin_ms"]),"line_start_utc":utc(event_line_origin(e)),
                      "qualification_utc":utc(e["qualified_at_ms"]),"trigger_open_utc":utc(e["trigger_open_ms"]),
                      "confirmation_utc":utc(t),"cutoff_before_ms":t-M15,"cutoff_at_ms":t,
                      "jump_utc":utc(t)[:16],"event_id":e["event_id"]})
    return cases


def parameters(parser):
    # Defaults are the original Pine inputs (tick size is external metadata).
    defaults=Settings(10)
    primary=PrimarySettings()
    parser.add_argument("--tick-units",type=int,required=True)
    for name in ("noise_length","atr15_length","atr4_length","swing_k","break_k","candidate_evidence","confirm_evidence"):
        value=getattr(defaults,name)
        parser.add_argument("--"+name.replace("_","-"),type=type(value),default=value)
    for name in ("candidate_depth","confirmed_depth","break_k"):
        parser.add_argument("--primary-"+name.replace("_","-"),type=float,default=getattr(primary,name))
    parser.add_argument("--mode",choices=("hybrid","choch_only"),default="hybrid")
    parser.add_argument("--profile",choices=("pine_reference","research_full_candidate"),default="pine_reference")
    parser.add_argument("--end-ms",type=int)


def from_args(args):
    return Settings(**{k:getattr(args,k) for k in asdict(Settings(10))}),PrimarySettings(
        hybrid=args.mode=="hybrid",candidate_depth=args.primary_candidate_depth,
        confirmed_depth=args.primary_confirmed_depth,break_k=args.primary_break_k)


def prepare(view,args):
    settings,primary=from_args(args)
    config=PINE_CONFIG if args.profile=="pine_reference" else CONFIG
    summary=build(view,settings,args.profile,args.end_ms,config,primary=primary)
    result=run_projection(view,PINE_ID if args.profile=="pine_reference" else FULL_ID,
                          summary["start_ms"],summary["end_ms"],summary["end_ms"])
    if not result["available"] or result["run_fingerprint"]!=summary["run_fingerprint"]:
        raise ValueError("published comparison identity mismatch")
    return {**summary,"settings":asdict(settings),"primary_settings":asdict(primary),
            "comparison_cases":comparison_cases(result),
            "note":"Python candidate comparison targets; not TradingView-verified. Price tick must be checked."}


def main():
    from research_poc.storage.configured import InspectionHistory
    parser=argparse.ArgumentParser(description=__doc__)
    parameters(parser)
    print(json.dumps(prepare(InspectionHistory(),parser.parse_args()),indent=2))


if __name__=="__main__":
    main()
