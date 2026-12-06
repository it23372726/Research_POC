"""Target real-data combined history build and replay validation."""
import json
from fastapi.testclient import TestClient
from research_poc.api.app import app
from research_poc.engine.primary_export import build,ENGINE_ID,FULL_START
from research_poc.engine.primary4 import PrimarySettings
from research_poc.engine.reference15 import Settings
from research_poc.engine.contracts import M15,H4
from research_poc.storage.configured import InspectionHistory


def require(ok,message):
    if not ok:
        raise RuntimeError(message)


def main():
    view=InspectionHistory()
    result=build(view,Settings(10),primary=PrimarySettings())
    print(json.dumps(result,indent=2))
    end=view.store.cutoff
    require(result["totals"]["states"]==247600 and result["prefix_rows"]==672,"Combined state accounting mismatch")
    require(result["totals"]["primary_events"]>0,"No Primary 4h events generated")
    with TestClient(app) as client:
        def get(t,start=FULL_START):
            response=client.get("/api/engine",params=dict(engine_id=ENGINE_ID,start_ms=start,end_ms=end,as_of_ms=t))
            require(response.status_code==200,f"Combined endpoint failed: {response.status_code}")
            return response.json()
        final=get(end)
        require(final["snapshot"]["at_ms"]==end and final["primary_mode"]=="hybrid" and
                not final["research_accepted"] and final["run_fingerprint"]==result["run_fingerprint"],"Combined identity mismatch")
        primary=[e for e in final["events"] if e["timeframe"]=="4h"]
        require(len(primary)==result["totals"]["primary_events"],"Primary ledger accounting mismatch")
        require(sum(e["timeframe"]=="15m" for e in final["events"])==result["totals"]["events"],"Internal ledger accounting mismatch")
        require(all(e["confirmed_at_ms"]%H4==0 and e["trigger_open_ms"]+H4==e["confirmed_at_ms"] for e in primary),
                "Nonclosed primary confirmation")
        require(all(e["qualified_at_ms"]<=e["confirmed_at_ms"]-M15 for e in primary if e["kind"]=="BOS"),
                "Primary weak target created on final 15m")
        for kind in ("BOS","CHoCH","Failed CHoCH"):
            candidates=[e for e in primary if e["kind"]==kind]
            if not candidates:
                print("No",kind,"in this run")
                continue
            e=candidates[0]
            t=e["confirmed_at_ms"]
            before=get(t-1,max(FULL_START,t-31*86400000))
            after=get(t,max(FULL_START,t-31*86400000))
            require(e not in before["events"] and e in after["events"],"Primary event cutoff leak")
            print("PASS: first 4H",kind,"confirmation",t)
        require(get(FULL_START+M15-1)["snapshot"] is None,"Future initial state")
        print("PASS: combined full-history export and causal 4H projection")


if __name__=="__main__":
    main()
