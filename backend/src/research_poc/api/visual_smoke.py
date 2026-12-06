"""Build drawing indices for both existing combined runs; no engine recalculation."""
import json
from fastapi.testclient import TestClient
from research_poc.api.app import app
from research_poc.engine.parity_workspace import CONFIG,PINE_CONFIG,FULL_ID,PINE_ID
from research_poc.engine.primary_export import load
from research_poc.engine.reference_visuals import build_index,get_index
from research_poc.storage.configured import InspectionHistory
from research_poc.engine.contracts import M15

def require(ok,message):
    if not ok:
        raise RuntimeError(message)

def main():
    view=InspectionHistory()
    with TestClient(app) as client:
        for selector,config in ((FULL_ID,CONFIG),(PINE_ID,PINE_CONFIG)):
            pointer=config.read_bytes()
            artifact=load(view,config)
            require(artifact is not None,"Missing selected reference run")
            summary=build_index(artifact)
            require(build_index(artifact)==summary,"Visual index not reproducible")
            require(pointer==config.read_bytes(),"Run pointer changed")
            ident=artifact[1]["identity"]
            start,end=ident["start_ms"],ident["end_ms"]
            counts=ident["primary_event_counts"]
            require(summary["pivot_labels"]==2*counts.get("BOS",0)+counts.get("Failed CHoCH",0),
                    "Confirmed pivot count mismatch")
            print(json.dumps(summary,indent=2))
            def get(cutoff):
                r=client.get("/api/engine",params=dict(engine_id=selector,start_ms=start,end_ms=end,
                                                         as_of_ms=cutoff,visuals=True))
                require(r.status_code==200,"Visual API failed: "+str(r.status_code))
                value=r.json()
                require(value["run_fingerprint"]==summary["run_fingerprint"],"Run identity changed")
                return value["reference_visuals"]
            first=get(start)
            require(first["lines"]==[] and first["pivots"]==[] and first["dashboard"] is None,
                    "Pre-first-state drawing leaked")
            final=get(end)
            require(final["dashboard"]["processed"]==(end-start)//M15,"Dashboard count mismatch")
            index=get_index(artifact)
            if index["pivots"]:
                t=index["pivots"][0]["available_at_ms"]
                require(not get(t-1)["pivots"] and len(get(t)["pivots"])>=1,"Pivot availability leak")
            retired=next((x for x in index["lines"] if x["end_ms"] is not None and x["end_ms"]>x["available_at_ms"]),None)
            if retired:
                a=retired["available_at_ms"]
                b=retired["end_ms"]
                before=get(b-1)
                candidates=[x for x in before["lines"] if x["available_at_ms"]==a and x["role"]==retired["role"] and x["origin_ms"]==retired["origin_ms"]]
                require(candidates and candidates[0]["active"] and candidates[0]["end_ms"]<b,
                        "Future retirement exposed")
                require(any(x["available_at_ms"]==a and x["role"]==retired["role"] and x["origin_ms"]==retired["origin_ms"] and not x["active"] and x["end_ms"]==b for x in get(b)["lines"]),
                        "Retired line not retained")
            print("PASS:",selector,"visual index, dashboard and causal replay projection")
        inventory=client.get("/api/reference-runs")
        require(inventory.status_code==200,"Run inventory failed")
        data=inventory.json()
        require(set(data["selected"])=={"pine_reference","research_full_candidate"},"Selected runs missing")
        require(all(any(r["run_fingerprint"]==key for r in data["runs"]) for key in data["selected"].values()),
                "Selected run absent from inventory")
        denied=client.post("/api/reference-runs/build",json={})
        require(denied.status_code==403,"Untrusted local mutation accepted")
        old=CONFIG.read_bytes()
        selected=client.post("/api/reference-runs/select",json={"run_fingerprint":data["selected"]["research_full_candidate"]},
            headers={"Origin":"http://127.0.0.1:5173","X-Research-Local":"reference"})
        require(selected.status_code==200 and CONFIG.read_bytes()==old,"Saved-run selection failed")
        print("PASS: run inventory, local mutation guard and saved-run selection")
    print("PASS: existing engine runs preserved; visual projection verified")

if __name__=="__main__":
    main()
