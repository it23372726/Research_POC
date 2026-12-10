"""Local chart transport and explicit reference-run management; no generic filesystem routes."""
from functools import lru_cache
import logging
from threading import Lock
from typing import Literal

from fastapi import FastAPI, HTTPException, Query, Request, Body
from starlette.middleware.trustedhost import TrustedHostMiddleware

INTERVALS = ("1m", "5m", "15m", "30m", "1h", "2h", "4h", "1d", "1w")
MAX_SAFE_JS_INT = (1 << 53) - 1
Interval = Literal["1m", "5m", "15m", "30m", "1h", "2h", "4h", "1d", "1w"]
logger = logging.getLogger(__name__)


def wire_row(row):
    """Serialize exact int64 quantity fields as decimal strings, never JS floats."""
    result = {}
    for key, value in row.items():
        if type(value) is int:
            if key.endswith("_units") or key == "trade_count":
                value = str(value)
            elif not 0 <= value <= MAX_SAFE_JS_INT:
                raise ValueError("timestamp or count exceeds safe JSON integer range")
        result[key] = value
    return result


def create_app(inspection=None):
    app = FastAPI(title="Research POC inspection API", version="1.0.0")
    app.add_middleware(TrustedHostMiddleware, allowed_hosts=["localhost", "127.0.0.1", "testserver"])

    @lru_cache(maxsize=1)
    def selected():
        if inspection is not None:
            return inspection
        from research_poc.storage.configured import InspectionHistory
        return InspectionHistory()

    def get_inspection():
        try:
            return selected()
        except Exception:
            logger.exception("Cannot open configured inspection dataset")
            raise HTTPException(503, "Local dataset configuration or evidence is unavailable.") from None

    @app.get("/api/metadata")
    def metadata():
        view = get_inspection()
        store = view.store
        first_ms = store.canonical_parts["1m"][0][0]["first_ms"]
        return {"symbol": "BTCUSDT", "market": "USD-M perpetual", "timezone": "UTC",
                "intervals": INTERVALS, "first_ms": first_ms, "cutoff_ms": store.cutoff,
                "canonical_fingerprint": store.canonical_key, "derived_fingerprint": store.derived_key,
                "aggregation_version": store.aggregation_version, "status": view.status,
                "quality_fingerprint": view.quality_fingerprint, "research_accepted": False,
                "price_scale": 2, "base_volume_scale": 3, "quote_volume_scale": 5}

    @app.get("/api/candles")
    def candles(interval: Interval, start_ms: int = Query(ge=0, le=MAX_SAFE_JS_INT),
                end_ms: int = Query(ge=0, le=MAX_SAFE_JS_INT),
                as_of_ms: int = Query(ge=0, le=MAX_SAFE_JS_INT),
                limit: int = Query(default=1500, ge=1, le=5000),
                direction: Literal["forward", "backward"] = "backward",
                cursor_ms: int | None = Query(default=None, ge=0, le=MAX_SAFE_JS_INT),
                include_incomplete: bool = True):
        if start_ms >= end_ms or (cursor_ms is not None and not start_ms <= cursor_ms < end_ms):
            raise HTTPException(422, "Invalid range or cursor.")
        view = get_inspection()
        try:
            page = view.query(interval, start_ms=start_ms, end_ms=end_ms, as_of_ms=as_of_ms,
                              limit=limit, direction=direction, cursor_ms=cursor_ms,
                              include_incomplete=include_incomplete)
            return {**page, "rows": [wire_row(row) for row in page["rows"]]}
        except Exception:
            logger.exception("Inspection query failed")
            raise HTTPException(503, "Dataset query or integrity check failed.") from None

    @app.get("/api/developing")
    def developing(interval: Interval, as_of_ms: int = Query(ge=0, le=MAX_SAFE_JS_INT)):
        from research_poc.market_data.replay import developing_at
        try:
            result = developing_at(get_inspection(), interval, as_of_ms)
            if result["developing"] is not None:
                result["developing"]["row"] = wire_row(result["developing"]["row"])
            return result
        except HTTPException:
            raise
        except Exception:
            logger.exception("Developing candle query failed")
            raise HTTPException(503, "Developing candle query failed.") from None

    external_lock = Lock()

    @lru_cache(maxsize=2)
    def external_index(engine_id):
        if engine_id.startswith('range-'):
            from research_poc.smc.range_owned_workspace import build
        elif engine_id.startswith('adaptive-smc-v2-'):
            from research_poc.smc.adaptive_lifecycle_workspace import build
        elif engine_id.startswith('adaptive-smc-'):
            from research_poc.smc.adaptive_structure_workspace import build
        elif engine_id.startswith('adaptive-'):
            from research_poc.smc.adaptive_workspace import build
        elif engine_id.startswith('cycle-'):
            from research_poc.smc.cycle_workspace import build
        elif engine_id.startswith('hierarchy-'):
            from research_poc.smc.hierarchy_workspace import build
        else:
            from research_poc.smc.external_workspace import build
        return build(get_inspection(), engine_id)

    @app.get("/api/engine")
    def engine(engine_id: Literal["diagnostic-range", "diagnostic-close", "reference15-candidate", "reference15-history", "reference15-primary4", "reference15-pine", "external-pw", "external-minute-pw", "hierarchy-geometric-it", "hierarchy-geometric-lt", "hierarchy-pw-it", "hierarchy-pw-lt", "hierarchy-minute-pw-it", "hierarchy-minute-pw-lt", "hierarchy-external-geometric-it", "hierarchy-external-geometric-lt", "hierarchy-external-pw-it", "hierarchy-external-pw-lt", "hierarchy-external-minute-pw-it", "hierarchy-external-minute-pw-lt", "cycle-pw", "cycle-minute-pw", "adaptive-pw-fine", "adaptive-pw-medium", "adaptive-pw-coarse", "adaptive-smc-fine", "adaptive-smc-medium", "adaptive-smc-coarse", "adaptive-smc-v2-fine", "adaptive-smc-v2-medium", "adaptive-smc-v2-coarse", "range-pw", "range-minute-pw"],
               start_ms: int = Query(ge=0, le=MAX_SAFE_JS_INT),
               end_ms: int = Query(ge=0, le=MAX_SAFE_JS_INT),
               as_of_ms: int = Query(ge=0, le=MAX_SAFE_JS_INT),
               visuals: bool = False):
        if start_ms >= end_ms:
            raise HTTPException(422, "Invalid overlay range.")
        view = get_inspection()
        try:
            if engine_id in ("external-pw", "external-minute-pw") or engine_id.startswith(("hierarchy-", "cycle-", "adaptive-", "range-")):
                # Serialize first builds; subsequent requests reuse the immutable index.
                with external_lock:
                    index = external_index(engine_id)
                return index.project(start_ms, end_ms, min(as_of_ms, view.store.cutoff))
            if engine_id in ("reference15-primary4", "reference15-pine"):
                from research_poc.engine.parity_workspace import run_projection
                return run_projection(view, engine_id, start_ms, end_ms, min(as_of_ms, view.store.cutoff), visuals=visuals)
            if engine_id == "reference15-history":
                from research_poc.engine.history_export import load as load_history, project as project_history
                return project_history(load_history(view), start_ms, end_ms, min(as_of_ms, view.store.cutoff))
            if engine_id == "reference15-candidate":
                from research_poc.engine.reference_artifact import load as load_reference, project as project_reference
                return project_reference(load_reference(view), start_ms, end_ms, min(as_of_ms, view.store.cutoff))
            from research_poc.engine.artifacts import load, project
            return project(load(view), engine_id, start_ms, end_ms, min(as_of_ms, view.store.cutoff))
        except Exception:
            logger.exception("Engine artifact query failed")
            raise HTTPException(503, "Local engine artifact is unavailable or invalid.") from None

    @app.get("/api/reference-runs")
    def reference_runs():
        from research_poc.engine.reference_runs import list_runs
        try:
            return list_runs(get_inspection())
        except HTTPException:
            raise
        except Exception:
            logger.exception("Reference run inventory failed")
            raise HTTPException(503,"Reference run inventory unavailable.") from None

    @app.post("/api/reference-runs/{action}")
    def manage_reference_run(action:Literal["build","select"],request:Request,payload:dict=Body(...)):
        from research_poc.engine.reference_runs import allowed_mutation,RUN_LOCK,build_run,select_run,parse_build
        if not allowed_mutation(request.headers):
            raise HTTPException(403,"Only explicit local workspace requests are allowed.")
        if not RUN_LOCK.acquire(blocking=False):
            raise HTTPException(409,"Another reference run operation is active.")
        try:
            view=get_inspection()
            if action=="select":
                if set(payload)!={"run_fingerprint"}:
                    raise HTTPException(422,"Invalid run selection.")
                return select_run(view,payload["run_fingerprint"])
            try:
                parse_build(payload)
            except (ValueError,TypeError) as e:
                raise HTTPException(422,str(e)) from None
            return build_run(view,payload)
        except HTTPException:
            raise
        except Exception:
            logger.exception("Reference run operation failed")
            raise HTTPException(503,"Run operation failed; previous selection retained. Check backend terminal.") from None
        finally:
            RUN_LOCK.release()

    return app


app = create_app()
