"""Range-owned internal SMC. Parent ExternalStudy is deliberately untouched."""
from dataclasses import replace
from research_poc.engine.contracts import WIDTHS
from research_poc.smc.external import ExternalStructure
from research_poc.smc.external_study import ExternalStudy

VERSION = 1


class ChildStructure(ExternalStructure):
    """Same PW geometry, with explicit provisional initialization/reversal."""
    def _break(self, bar, level, kind, protection):
        prior = self.phase
        e = super()._break(bar, level, kind, protection)
        if kind == "initial_break":
            self.phase = "initial"
        elif kind == "CHoCH" and prior == "initial":
            self.phase = "initial"
            e = replace(e, kind="Initial Reset")
        elif kind == "CHoCH" and prior == "transition":
            self.phase = "confirmed"
            e = replace(e, kind="Failed CHoCH")
        return e


class RangeOwnedStudy:
    """One continuous parent and detector per timeframe; one child per range.

    Parent evaluated first. A new child starts on the next completed candle,
    never on the qualification/exit close. Child input is the same causal
    base swing stream, restricted by origin to its current contiguous
    contained candle segment. No detector replay, clipping, or backdating.
    """
    def __init__(self, tf, method="previous_wick", read_minutes=None):
        self.tf, self.method = tf, method
        self.parent = ExternalStudy(tf, method, read_minutes)
        self.owner = self.bounds = self.parent_cycle = None
        self.qualified_at = None
        self.child = None
        self.child_started = None
        self.child_epoch = 0
        self.notes = ()

    def _close_child(self):
        self.child = None
        self.child_started = None

    def _range(self, state):
        s, w = state["strong"], state["weak"]
        if not s or not w:
            return None
        if s["side"] == w["side"] or (s["side"] == "low") != (state["direction"] == "bullish"):
            raise ValueError("invalid parent range sides")
        low, high = (s,w) if s["side"] == "low" else (w,s)
        if low["price_units"] >= high["price_units"]:
            raise ValueError("invalid parent range geometry")
        return (f"range-v1:{self.tf}:{self.method}:{state['segment']}:{s['qualified_at_ms']}:{w['qualified_at_ms']}:{s['source_minute_ms']}:{w['source_minute_ms']}",
                (low["price_units"], high["price_units"]),
                max(s["qualified_at_ms"],w["qualified_at_ms"]))

    def update(self, bar):
        raw, outer, state = self.parent.update(bar)
        notes = []
        prior_owner = self.owner
        prior_cycle = self.parent_cycle
        current = self._range(state)
        if "discontinuity" in state["diagnostics"]:
            self.parent_cycle = None
        if outer:
            self.parent_cycle = outer[-1].event_id
        if current is None or current[0] != self.owner:
            if self.owner is not None:
                notes.append("parent_range_closed")
            self._close_child()
            if current is None:
                self.owner = self.bounds = self.qualified_at = None
            else:
                self.owner,self.bounds,self.qualified_at = current
                notes.append("parent_range_opened")
        child_events = ()
        if self.owner is not None and self.owner == prior_owner and not outer:
            low, high = self.bounds
            # Preserve parent on wick sweeps. Child containment is strict
            # in price (equality allowed); an excursion creates a child
            # segment boundary, not an external event or price clipping.
            if (not bar.complete or not bar.trade_count or
                    bar.low_units < low or bar.high_units > high):
                if self.child is not None:
                    notes.append("child_containment_reset")
                notes.append("child_outside_range_bar")
                self._close_child()
            else:
                if self.child is None:
                    self.child = ChildStructure(self.tf,self.method)
                    self.child_epoch += 1
                    self.child_started = bar.open_ms
                    notes.append("child_segment_started")
                # Child has one contiguous local segment. Global detector
                # keeps its state; old-origin delayed observations excluded.
                eligible = tuple(replace(s,segment=1) for s in raw
                                 if s.origin_ms >= self.child_started)
                child_events = self.child.update(bar,eligible)
        self.notes = tuple(notes)
        child_state = self.child.snapshot() if self.child is not None else None
        if child_state is not None:
            for role in ("strong","weak","impulse"):
                p = child_state[role]
                if p is not None and not self.bounds[0] <= p["price_units"] <= self.bounds[1]:
                    raise ValueError("child level escaped parent range")
        return raw,outer,child_events,{"parent":state,"child":child_state,
            "range_id":self.owner,"range_bounds":self.bounds,"range_available_at_ms":self.qualified_at,
            "parent_cycle_id":self.parent_cycle,"prior_parent_cycle_id":prior_cycle,
            "child_epoch":self.child_epoch,"child_started_ms":self.child_started,
            "diagnostics":self.notes}
