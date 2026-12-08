"""Website comparison of ranked observations and immutable selected turns."""
from collections import Counter
from hashlib import sha256

from research_poc.engine.contracts import WIDTHS
from research_poc.smc.external_workspace import SeriesIndex, ExternalIndex, swing_wire, event_wire, level_wire
from research_poc.smc.hierarchy_external import HierarchyExternal
from research_poc.smc.hierarchy import HierarchyStudy

ENGINES = {f"hierarchy-{name}-{term}": (method, rank)
           for name, method in (("geometric", "three_bar"), ("pw", "previous_wick"), ("minute-pw", "minute_pw"))
           for term, rank in (("it", 2), ("lt", 3))}
ENGINES.update({k.replace("hierarchy-", "hierarchy-external-", 1): v for k, v in tuple(ENGINES.items())})


def drawing(s, role):
    result = swing_wire(s)
    selected = role == "selected"
    result.update(hierarchy_role=role, hierarchy_rank=s.rank, hierarchy_segment=s.segment,
                  evidence_at_ms=s.evidence_at_ms if selected else s.available_at_ms,
                  bridge=s.bridge if selected else False,
                  left_anchor_ms=s.left_anchor_ms if selected else None,
                  right_anchor_ms=s.right_anchor_ms if selected else s.source_minute_ms)
    label = s.classification if selected else s.label
    if selected and not s.bridge:
        label += " · " + s.label
    result["label"] = s.timeframe.upper() + " " + label
    return result


class HierarchySeries(SeriesIndex):
    def __init__(self, tf, rank):
        super().__init__(tf)
        self.rank = rank
        self.counts = Counter()
        self.last_selected = None
        self.max_delay_ms = 0
        self.max_interval_ms = 0
        self.delay_slots = Counter()
        self.pending_at_end = 0

    def append_hierarchy(self, bar, ranked, selected, state, structure=None, events=()):
        t = bar.available_at_ms
        if bar.timeframe != self.tf or (self.times and t <= self.times[-1]):
            raise ValueError("invalid hierarchy index order")
        if self.first_open is None:
            self.first_open = bar.open_ms
        for s in ranked:
            if s.available_at_ms != t or s.rank != self.rank:
                raise ValueError("invalid rank availability")
            self.swings.append(drawing(s, "ranked"))
        for s in selected:
            previous = self.last_selected
            if (s.available_at_ms != t or s.evidence_at_ms > t
                    or (previous is not None and s.segment == previous.segment
                        and (s.side == previous.side or s.source_minute_ms <= previous.source_minute_ms
                             or (previous.price_units <= s.price_units if previous.side == "high" else previous.price_units >= s.price_units)))):
                raise ValueError("invalid selected hierarchy turn")
            if previous is not None and s.segment == previous.segment:
                self.max_interval_ms = max(self.max_interval_ms, t - previous.available_at_ms)
            self.last_selected = s
            self.delay_slots[(t - s.origin_ms) // WIDTHS[self.tf]] += 1
            self.swings.append(drawing(s, "selected"))
            self.max_delay_ms = max(self.max_delay_ms, t - s.origin_ms)
        self.counts["ranked"] += len(ranked)
        self.counts["selected"] += len(selected)
        self.counts["bridges"] += sum(s.bridge for s in selected)
        self.counts.update(state["diagnostics"])
        self.pending_at_end = state["pending"]
        term = "Intermediate" if self.rank == 2 else "Long-term"
        last = state["last_selected"]
        description = term + " hierarchy · " + (last.classification if last else "awaiting selection")
        notes = [f"{self.tf.upper()} ranked: {self.counts['ranked']}, selected: {self.counts['selected']}, pending: {state['pending']}"]
        if last:
            notes.append(f"{self.tf.upper()} latest selected {last.classification}: {last.price_units} price units; available {last.available_at_ms}")
        notes.extend(self.tf.upper() + " " + n for n in state["diagnostics"])
        self.times.append(t)
        levels = []
        if structure is not None:
            direction = structure["direction"]
            description = f"{direction or 'unresolved'} · {structure['phase']} · {term}"
            for role in ("strong", "weak"):
                if structure[role]:
                    levels.append(level_wire(self.tf, structure[role], role, direction))
            self.counts.update("structure_" + n for n in structure["diagnostics"])
            notes.extend(self.tf.upper() + " " + n for n in structure["diagnostics"])
            for e in events:
                if e.confirmed_at_ms != t or e.timeframe != self.tf or (self.event_times and t <= self.event_times[-1]):
                    raise ValueError("invalid hierarchy break order")
                wire = event_wire(e)
                wire["reason"] = "Hierarchy external: completed close through " + ("protected boundary" if e.kind == "CHoCH" else "qualified ranked reference")
                self.events.append(wire)
                self.event_times.append(t)
                self.counts[e.kind] += 1
        compact = (description, levels, notes)
        self.states.append(self.states[-1] if self.states and self.states[-1] == compact else compact)

    def finish(self):
        # Promotions arrive asynchronously across sides. Sort the immutable
        # display index by source only after building; availability is still
        # checked on every projection, including a rewind.
        self.swings.sort(key=lambda s: (s["source_minute_ms"], s["available_at_ms"], s["hierarchy_role"]))
        self.swing_sources = [s["source_minute_ms"] for s in self.swings]

    def summary(self):
        n = sum(self.delay_slots.values())
        middle = ((n - 1) // 2, n // 2)
        med = []
        seen = 0
        for delay, count in sorted(self.delay_slots.items()):
            med.extend(delay for k in middle if seen <= k < seen + count)
            seen += count
        return {"rows": len(self.times), **dict(self.counts),
                "pending_at_end": self.pending_at_end,
                "median_selected_origin_delay_hours": (sum(med) / 2 * WIDTHS[self.tf] / 3600000) if n else None,
                "max_selected_origin_delay_hours": self.max_delay_ms / 3600000,
                "max_inter_selection_hours": self.max_interval_ms / 3600000}


class HierarchyIndex(ExternalIndex):
    def __init__(self, view, engine_id, series):
        super().__init__(view, engine_id, series)
        self.fingerprint = sha256((self.fingerprint + ":hierarchy-v2").encode()).hexdigest()

    def project(self, start, end, cutoff):
        result = super().project(start, end, cutoff)
        method, rank = ENGINES[self.engine_id]
        result.update(hierarchy_rank=rank, hierarchy_method=method, selection_only=not self.engine_id.startswith('hierarchy-external-'))
        return result


def build(view, engine_id):
    from research_poc.smc.internal import bars_until
    from research_poc.smc.minute_pw import MinuteCursor
    from research_poc.smc.swing_review import minute_history
    method, rank = ENGINES[engine_id]
    if view.store.aggregation_version != 2:
        raise ValueError("V2 trade-aware geometry required")
    end = view.store.cutoff
    series = {}
    for tf in WIDTHS:
        reader = MinuteCursor(minute_history(view, 0, end)).read if method == "minute_pw" else None
        study = HierarchyStudy(tf, method, rank, reader)
        index = HierarchySeries(tf, rank)
        machine = HierarchyExternal(tf, method, rank) if engine_id.startswith("hierarchy-external-") else None
        for bar in bars_until(view, tf, end):
            ranked, selected, state = study.update(bar)
            events = machine.update(bar, selected) if machine else ()
            index.append_hierarchy(bar, ranked, selected, state, machine.snapshot() if machine else None, events)
        index.finish()
        series[tf] = index
    return HierarchyIndex(view, engine_id, series)


def main():
    import argparse
    import json
    from research_poc.storage.configured import InspectionHistory
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--method", choices=("geometric", "pw", "minute-pw"), default="pw")
    p.add_argument("--rank", choices=("it", "lt"), default="it")
    p.add_argument("--external", action="store_true", help="include external BOS/CHoCH and protection")
    a = p.parse_args()
    view = InspectionHistory()
    prefix = "hierarchy-external" if a.external else "hierarchy"
    run = build(view, f"{prefix}-{a.method}-{a.rank}")
    print(json.dumps({"engine_id": run.engine_id, **run.identity,
                      "timeframes": {tf: s.summary() for tf, s in run.series.items()},
                      "research_accepted": False}, indent=2))


if __name__ == "__main__":
    main()
