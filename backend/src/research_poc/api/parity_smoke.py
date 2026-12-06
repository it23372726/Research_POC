"""Build fixed-anchor candidate without replacing the full-history selection."""
import argparse
import json
from fastapi.testclient import TestClient
from research_poc.api.app import app
from research_poc.engine.parity_workspace import CONFIG, PINE_ID, FULL_ID, parameters, prepare
from research_poc.engine.contracts import M15
from research_poc.engine.reference15 import START
from research_poc.storage.configured import InspectionHistory


def require(value,message):
    if not value:
        raise RuntimeError(message)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parameters(parser)
    args=parser.parse_args()
    require(args.profile=="pine_reference","Smoke requires fixed-anchor profile")
    view=InspectionHistory()
    full_pointer=CONFIG.read_bytes()
    result=prepare(view,args)
    print(json.dumps(result,indent=2))
    require(CONFIG.read_bytes()==full_pointer,"Full-history selection was changed")
    require(result["start_ms"]==START and result["totals"]["states"]==(result["end_ms"]-START)//M15,
            "Fixed-anchor state coverage mismatch")
    require(result["comparison_cases"],"No comparison events produced")
    end=result["end_ms"]
    with TestClient(app) as client:
        def get(engine,t):
            response=client.get("/api/engine",params=dict(engine_id=engine,start_ms=START,end_ms=end,as_of_ms=t))
            require(response.status_code==200,f"Engine API failed: {response.status_code}")
            return response.json()
        full=get(FULL_ID,end)
        fixed=get(PINE_ID,end)
        require(full["available"] and fixed["available"] and fixed["in_range"],"Missing selected run")
        require(fixed["initialization_profile"]=="pine_reference" and fixed["start_ms"]==START,
                "Wrong comparison initialization")
        require(fixed["run_fingerprint"]==result["run_fingerprint"] and
                fixed["settings"]==result["settings"] and fixed["primary_settings"]==result["primary_settings"],
                "Comparison identity or settings mismatch")
        require(not fixed["research_accepted"] and not fixed["reference_parity_verified"],
                "Unexpected research acceptance")
        require(not get(PINE_ID,START-1)["in_range"],"Pre-anchor output")
        require(get(PINE_ID,START)["snapshot"] is None,"State before first completed 15m")
        for case in result["comparison_cases"]:
            t=case["cutoff_at_ms"]
            before=get(PINE_ID,t-1)
            after=get(PINE_ID,t)
            require(all(e["event_id"]!=case["event_id"] for e in before["events"]) and
                    any(e["event_id"]==case["event_id"] for e in after["events"]),
                    "Comparison event availability boundary mismatch")
            print("PASS:",case["timeframe"],case["kind"],case["confirmation_utc"])
    print("PASS: separate fixed-anchor comparison run and causal transport")
    print("Reference parity still requires matched TradingView outputs.")


if __name__=="__main__":
    main()
