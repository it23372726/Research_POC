"""Verify the first real reference candidate through the local HTTP transport."""
from fastapi.testclient import TestClient
from research_poc.api.app import app
from research_poc.engine.reference15 import Settings, START
from research_poc.engine.reference_artifact import build, ENGINE_ID, END
from research_poc.storage.configured import InspectionHistory


def require(ok, message):
    if not ok:
        raise RuntimeError(message)


def main():
    # Provisional reference tick (0.10 USDT), not a TradingView-verified setting.
    view=InspectionHistory()
    result=build(view,Settings(10))
    require(result["raw_baseline_match"] is True,"Independent May trace check failed")
    require(result["candles"]==2976 and result["prefix_verified"]==672,"Unexpected trace coverage")
    require(result["events"]=={"Bootstrap Resolve":7,"BOS":12,"CHoCH":4,"Failed CHoCH":3,"Priming Reset":3},
            "Unexpected candidate event counts")
    print("PASS: independent May 2024 raw trace",result["trace_sha256"])
    print("Candidate events:",result["events"])
    print("Candidate pivots:",result["raw_pivots"])
    print("Run fingerprint:",result["run_fingerprint"])
    with TestClient(app) as client:
        def get(t):
            response=client.get("/api/engine",params=dict(engine_id=ENGINE_ID,start_ms=START,end_ms=END,as_of_ms=t))
            require(response.status_code==200,"Reference API request failed")
            return response.json()
        final=get(END)
        require(final["available"] and final["in_range"] and not final["diagnostic_only"] and
                not final["reference_parity_verified"] and not final["research_accepted"] and
                final["run_fingerprint"]==result["run_fingerprint"],"Reference identity/status mismatch")
        require(len(final["events"])==29,"Missing candidate events")
        require(all(e["timeframe"]=="15m" for e in final["events"]),"Unexpected 4h event")
        event=next(e for e in final["events"] if e["kind"]=="BOS")
        t=event["confirmed_at_ms"]
        before,after=get(t-1),get(t)
        require(event not in before["events"] and event in after["events"],"BOS visibility boundary failed")
        require(after["snapshot"]["at_ms"]==t,"Snapshot availability mismatch")
        require(after["snapshot"]["context_state"]=="4H structure not implemented","Unexpected context state")
        require(not get(END+900000)["in_range"],"Outside-run output")
        print("First BOS confirmation UTC milliseconds:",t)
        print("PASS: reference candidate replay and provenance projection")


if __name__=="__main__":
    main()
