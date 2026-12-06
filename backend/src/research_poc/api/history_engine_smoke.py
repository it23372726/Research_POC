"""Build the full usable inspection candidate and verify real-data transport."""
from fastapi.testclient import TestClient
from research_poc.api.app import app
from research_poc.engine.history_export import FULL_START, ENGINE_ID, build
from research_poc.engine.reference15 import Settings
from research_poc.engine.contracts import M15
from research_poc.storage.configured import InspectionHistory
import json


def require(ok,message):
    if not ok:
        raise RuntimeError(message)


def main():
    view=InspectionHistory()
    result=build(view,Settings(10))
    print(json.dumps(result,indent=2))
    end=view.store.cutoff
    require(result["start_ms"]==FULL_START and result["end_ms"]==end,"Coverage mismatch")
    require(result["totals"]["states"]==247600 and result["prefix_rows"]==672,"State accounting mismatch")
    require(result["totals"]["events"]>0 and result["totals"]["pivots"]>0,"Empty structural ledgers")
    with TestClient(app) as client:
        def get(t,start,end_range):
            response=client.get("/api/engine",params=dict(engine_id=ENGINE_ID,start_ms=start,end_ms=end_range,as_of_ms=t))
            require(response.status_code==200,f"Engine endpoint failed: {response.status_code}")
            return response.json()
        require(not get(FULL_START-1,0,end)["in_range"],"Pre-initialization state exposed")
        require(get(FULL_START+M15-1,FULL_START,end)["snapshot"] is None,"Future first state")
        first=get(FULL_START+M15,FULL_START,end)
        require(first["snapshot"]["at_ms"]==FULL_START+M15,"First state missing")
        final=get(end,end-31*86400000,end)
        require(final["available"] and final["in_range"] and final["snapshot"]["at_ms"]==end and
                final["run_fingerprint"]==result["run_fingerprint"] and not final["research_accepted"],
                "Dataset-end state unavailable")
        whole=get(end,FULL_START,end)
        require(len(whole["events"])==result["totals"]["events"],"Event ledger projection mismatch")
        e=next(e for e in whole["events"] if e["kind"]=="BOS")
        t=e["confirmed_at_ms"]
        require(e not in get(t-1,FULL_START,end)["events"] and e in get(t,FULL_START,end)["events"],
                "BOS confirmation boundary failed")
    print("PASS: full-history engine export and as-of API smoke check")


if __name__=="__main__":
    main()
