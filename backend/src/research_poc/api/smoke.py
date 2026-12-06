"""Local real-data API smoke check (requires selected inspection configuration)."""
from fastapi.testclient import TestClient
from research_poc.api.app import app, INTERVALS


def require(condition, message):
    if not condition:
        raise RuntimeError(message)


def main():
    with TestClient(app) as client:
        response = client.get("/api/metadata")
        require(response.status_code == 200, "Configured dataset is unavailable")
        meta = response.json()
        require(meta["aggregation_version"] == 2 and not meta["research_accepted"],
                "Unexpected inspection status")
        for tf in INTERVALS:
            response = client.get("/api/candles", params=dict(
                interval=tf, start_ms=0, end_ms=meta["cutoff_ms"],
                as_of_ms=meta["cutoff_ms"], limit=5))
            require(response.status_code == 200, f"Query failed: {tf}")
            page = response.json()
            require(len(page["rows"]) == 5, f"Unexpected row count: {tf}")
            require(all(r["is_closed"] and r["available_at_ms"] <= meta["cutoff_ms"]
                        and isinstance(r["quote_volume_units"], str) for r in page["rows"]),
                    f"Invalid candle wire contract: {tf}")
            require(len(page["inspection_metadata"]["annotations"]) == 5, "Missing quality annotations")
            print(f"PASS: {tf} inspection page")

        start = 1714521600000
        for tf, width in (("15m", 900000), ("4h", 14400000)):
            for offset, count in ((width-1, 0), (width, 1)):
                response = client.get("/api/candles", params=dict(
                    interval=tf, start_ms=start, end_ms=start+width,
                    as_of_ms=start+offset))
                require(response.status_code == 200 and len(response.json()["rows"]) == count,
                        f"Replay boundary failed: {tf} at offset {offset}")
            print(f"PASS: {tf} replay boundary")

        start = 1730145600000
        response = client.get("/api/candles", params=dict(
            interval="4h", start_ms=start, end_ms=start+14400000,
            as_of_ms=start+14400000))
        require(response.status_code == 200, "Disputed window unavailable")
        page = response.json()
        require(len(page["rows"]) == 1 and
                page["inspection_metadata"]["annotations"][0]["source_quality"] == "source_disagreement",
                "Expected source disagreement annotation")
        print("PASS: disputed candle preserved and flagged")
        print("PASS: configured API smoke check")


if __name__ == "__main__":
    main()
