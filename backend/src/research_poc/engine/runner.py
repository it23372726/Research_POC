"""Causal coordinator and two explicitly non-SMC diagnostic engines."""
from dataclasses import asdict

from research_poc.engine.contracts import (
    CompletedCandle, DecisionBatch, StructuralEvent, StructuralLevel, MarketStateSnapshot,
    M15, H4, WIDTHS,
)

MAX_SPAN = 14 * 86400000


class DiagnosticEngine:
    """Tests engine/rendering plumbing. No SMC definitions or trading signals."""
    version = "1.0.0"

    def __init__(self, mode):
        if mode not in ("range", "close"):
            raise ValueError("unknown diagnostic mode")
        self.mode = mode
        self.engine_id = "diagnostic-" + mode
        self.previous = {"15m": None, "4h": None}
        self.state = {"15m": "uninitialized", "4h": "uninitialized"}
        self.last = None

    def levels(self, candle):
        if candle is None:
            return ()
        tf, t = candle.timeframe, candle.available_at_ms
        if self.mode == "range":
            anchors = (("upper", candle.high_units, candle.high_source_ms),
                       ("lower", candle.low_units, candle.low_source_ms))
        else:
            anchors = (("previous_close", candle.close_units, candle.available_at_ms-60000),)
        return tuple(StructuralLevel(f"{tf}:{t}:{role}", tf, role, price, origin, t)
                     for role, price, origin in anchors)

    def process(self, batch):
        if self.last is not None and batch.at_ms != self.last + M15:
            raise ValueError("nonconsecutive engine batch")
        self.last = batch.at_ms
        events, notes = [], []
        due = [("15m", batch.decision)]
        if batch.context_due:
            due.append(("4h", batch.context))
        # Diagnostic policy only: missing/incomplete/zero-trade input resets that
        # timeframe's previous reference. Never silently bridge a missing slot.
        for tf, candle in due:
            prev = self.previous[tf]
            if candle is None or not candle.complete or not candle.trade_count:
                self.previous[tf] = None
                self.state[tf] = "unavailable"
                notes.append(f"{tf}: missing, incomplete or inactive input; diagnostic reset")
                continue
            self.state[tf] = "ready"
            for level in self.levels(prev):
                direction = None
                if level.role == "upper" and candle.close_units > level.price_units:
                    direction = "above"
                elif level.role == "lower" and candle.close_units < level.price_units:
                    direction = "below"
                elif level.role == "previous_close" and candle.close_units != level.price_units:
                    direction = "above" if candle.close_units > level.price_units else "below"
                if direction:
                    events.append(StructuralEvent(
                        f"{self.engine_id}:{tf}:{batch.at_ms}:{level.role}", "diagnostic_close_"+direction,
                        tf, direction, level.price_units, level.origin_ms, level.qualified_at_ms,
                        batch.at_ms, candle.open_ms, "Diagnostic comparison against previous completed candle"))
            self.previous[tf] = candle
        snapshot = MarketStateSnapshot(batch.at_ms, self.state["15m"], self.state["4h"],
            tuple(level for tf in ("15m", "4h") for level in self.levels(self.previous[tf])), tuple(notes))
        return tuple(events), snapshot


# Trusted local factories only; no dynamic user-code loading.
REGISTRY = {"diagnostic-range": lambda: DiagnosticEngine("range"),
            "diagnostic-close": lambda: DiagnosticEngine("close")}


def coordinate(start_ms, end_ms, decision_rows, context_rows):
    if (type(start_ms) is not int or type(end_ms) is not int or start_ms < 0
            or start_ms % H4 or end_ms % M15 or not 0 < end_ms-start_ms <= MAX_SPAN):
        raise ValueError("diagnostic run requires aligned start/end and at most 14 days")

    def index(rows, tf):
        result = {}
        previous = -1
        for row in rows:
            candle = CompletedCandle.from_row(tf, row)
            t = candle.available_at_ms
            if candle.open_ms < start_ms or not start_ms < t <= end_ms or t <= previous:
                raise ValueError("out-of-scope or unordered engine input")
            result[t] = candle
            previous = t
        return result

    decision, context = index(decision_rows, "15m"), index(context_rows, "4h")
    for t in range(start_ms+M15, end_ms+1, M15):
        yield DecisionBatch(t, decision.get(t), t % H4 == 0, context.get(t))


def run_engine(engine_id, start_ms, end_ms, decision_rows, context_rows):
    engine = REGISTRY[engine_id]()
    events, snapshots = [], []
    for batch in coordinate(start_ms, end_ms, decision_rows, context_rows):
        output, state = engine.process(batch)
        for event in output:
            if not event.origin_ms < event.qualified_at_ms <= event.confirmed_at_ms == batch.at_ms:
                raise ValueError("invalid event causality")
            events.append(asdict(event))
        if state.at_ms != batch.at_ms or any(l.qualified_at_ms > batch.at_ms for l in state.levels):
            raise ValueError("invalid snapshot causality")
        snapshots.append(asdict(state))
    return {"engine_id": engine.engine_id, "version": engine.version, "diagnostic_only": True,
            "events": events, "snapshots": snapshots}
