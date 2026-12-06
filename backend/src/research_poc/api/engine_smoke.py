"""Target-machine real-data replay and diagnostic engine transport checks."""
from fastapi.testclient import TestClient

from research_poc.api.app import app
from research_poc.engine.contracts import M15, H4
from research_poc.engine.artifacts import build
from research_poc.storage.configured import InspectionHistory

START = 1714521600000
END = START + 7*86400000


def require(ok, message):
    if not ok:
        raise RuntimeError(message)


def main():
    view = InspectionHistory()
    first = build(view, START, END)
    second = build(view, START, END)
    require(first == second, "Diagnostic artifact reproducibility failed")
    print("PASS: diagnostic run reproducibility", first["run_fingerprint"])
    for key, counts in first["runs"].items():
        require(counts["snapshots"] == 672, f"Unexpected snapshot count {key}")
        print(key, counts)

    with TestClient(app) as client:
        def get(path, **params):
            response = client.get(path, params=params)
            require(response.status_code == 200, f"{path}: {response.status_code}")
            return response.json()

        for tf, width in (("15m", M15), ("4h", H4)):
            cutoff = START + 60000
            partial = get("/api/developing", interval=tf, as_of_ms=cutoff)["developing"]
            require(partial is not None, f"Missing developing {tf} candle")
            row = partial["row"]
            require(row["open_time_ms"] == START and row["available_at_ms"] == START+width and
                    not row["is_closed"] and not row["is_complete"] and
                    row["observed_count"] == 1 and partial["observed_through_ms"] == cutoff,
                    f"Invalid developing {tf} prefix")
            require(get("/api/developing", interval=tf, as_of_ms=START+width)["developing"] is None,
                    f"Unexpected partial at completed {tf} boundary")
            for offset, count in ((width-1,0),(width,1)):
                rows = get("/api/candles",interval=tf,start_ms=START,end_ms=START+width,
                           as_of_ms=START+offset)["rows"]
                require(len(rows)==count,f"Invalid completed {tf} cutoff")
            print(f"PASS: {tf} developing/completed separation")

        for engine_id in first["runs"]:
            previous = set()
            for cutoff in (START, START+M15-1, START+M15, START+H4-1, START+H4, END):
                result = get("/api/engine",engine_id=engine_id,start_ms=START,end_ms=END,
                             as_of_ms=cutoff)
                require(result["available"] and result["in_range"] and result["diagnostic_only"] and
                        not result["research_accepted"] and result["run_fingerprint"]==first["run_fingerprint"],
                        "Diagnostic identity mismatch")
                require(all(e["confirmed_at_ms"]<=cutoff for e in result["events"]),"Future event leaked")
                current = {e["event_id"] for e in result["events"]}
                require(previous <= current,"Confirmed event history was rewritten")
                previous = current
                state=result["snapshot"]
                if cutoff < START+M15:
                    require(state is None,"Future snapshot leaked")
                else:
                    require(state["at_ms"]<=cutoff,"Future snapshot leaked")
                    require(state["context_state"]==("uninitialized" if cutoff<START+H4 else "ready"),
                            "4h context schedule mismatch")
            outside=get("/api/engine",engine_id=engine_id,start_ms=START,end_ms=END,
                        as_of_ms=END+M15)
            require(not outside["in_range"] and not outside["events"] and outside["snapshot"] is None,
                    "Outside-run state exposed")
            print("PASS:",engine_id,"as-of projection and immutable confirmed-event prefix")
    print("PASS: engine workspace smoke check")


if __name__ == "__main__":
    main()
