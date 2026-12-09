"""Indexed selection-only replay and adaptive scale comparison audit."""
from collections import Counter
from datetime import datetime, timezone
from hashlib import sha256
from statistics import median

from research_poc.engine.contracts import WIDTHS
from research_poc.smc.adaptive_legs import AdaptiveStudy, PROFILES, WINDOW, WARMUP, VERSION, magnitude, positive_leg
from research_poc.smc.external_workspace import SeriesIndex, ExternalIndex, swing_wire

ENGINES = {"adaptive-pw-" + p: p for p in PROFILES}
HOUR = 3600000


def utc(t):
    return datetime.fromtimestamp(t / 1000, timezone.utc).isoformat()


def distribution(values, divisor=1):
    if not values:
        return None
    v = sorted(values)
    return {"min": v[0]/divisor, "median": median(v)/divisor,
            "p90": v[(9*(len(v)-1))//10]/divisor, "max": v[-1]/divisor}


class AdaptiveSeries(SeriesIndex):
    def __init__(self, tf, profile):
        super().__init__(tf)
        self.profile = profile
        self.counts = Counter()
        self.previous = None
        self.delays = []
        self.evidence_delays = []
        self.leg_bps = []
        self.scales = []
        self.gaps = []
        self.segment = 0
        self.segment_start = None
        self.last_close = None
        self.tail_gaps = []

    def append_adaptive(self, bar, raw, selected, state):
        t = bar.available_at_ms
        if bar.timeframe != self.tf or (self.times and t <= self.times[-1]):
            raise ValueError("invalid adaptive index order")
        if self.first_open is None:
            self.first_open = bar.open_ms
        if "discontinuity" in state["diagnostics"]:
            self.finish_segment()
        if bar.complete and bar.trade_count and self.segment_start is None:
            self.segment_start = bar.open_ms
        self.segment = state["segment"]
        self.last_close = t if bar.complete and bar.trade_count else None
        self.counts.update(state["diagnostics"])
        self.counts["raw"] += len(raw)
        self.counts["selected"] += len(selected)
        if state["scale"] is None:
            self.counts["scale_not_ready_bars"] += 1
        else:
            self.scales.append(state["scale"] * 10000)
        for s in raw:
            w = swing_wire(s)
            w.update(adaptive_role="raw", adaptive_segment=s.segment)
            self.swings.append(w)
        for s in selected:
            if s.available_at_ms != t:
                raise ValueError("invalid adaptive availability")
            prev = self.previous
            if prev is not None:
                if prev.segment != s.segment or not positive_leg(prev, s):
                    raise ValueError("invalid adaptive path")
                self.leg_bps.append(magnitude(prev.price_units, s.price_units)*10000)
                self.gaps.append((t-prev.available_at_ms, prev.available_at_ms, t))
            elif self.segment_start is not None:
                self.tail_gaps.append(("startup", t-self.segment_start, self.segment_start, t))
            self.previous = s
            self.delays.append(t - s.source_minute_ms)
            self.evidence_delays.append(t - s.evidence_at_ms)
            w = swing_wire(s)
            w.update(adaptive_role="selected", adaptive_segment=s.segment,
                     evidence_at_ms=s.evidence_at_ms, reversal_source_ms=s.reversal_source_ms,
                     reversal_price_units=str(s.reversal_price_units), scale=s.scale,
                     threshold=s.threshold, reversal_magnitude=s.reversal_magnitude)
            self.swings.append(w)
        self.times.append(t)
        last = state["last_selected"]
        notes = [f"{self.tf.upper()} raw {self.counts['raw']} · selected {self.counts['selected']} · scale samples {state['sample_count']}"]
        if state["scale"] is not None:
            notes.append(f"{self.tf.upper()} prior median {state['scale']*10000:.2f} log-bps; threshold {state['scale']*PROFILES[self.profile]*10000:.2f} log-bps")
        if last:
            notes.append(f"{self.tf.upper()} last selected {last.classification} at {utc(last.source_minute_ms)}; available {utc(last.available_at_ms)}")
        notes.extend(self.tf.upper()+" "+n for n in state["diagnostics"])
        self.states.append((f"Adaptive {self.profile} · " + (last.classification if last else "awaiting selection"), [], notes))

    def finish_segment(self):
        if self.segment_start is not None and self.last_close is not None:
            start = self.previous.available_at_ms if self.previous else self.segment_start
            self.tail_gaps.append(("tail" if self.previous else "unselected_segment", self.last_close-start, start, self.last_close))
        self.previous = None
        self.segment_start = None
        self.last_close = None

    def finish(self):
        self.finish_segment()
        self.swings.sort(key=lambda s: (s["source_minute_ms"], s["available_at_ms"], s["adaptive_role"]))
        self.swing_sources = [s["source_minute_ms"] for s in self.swings]

    def summary(self):
        return {"rows": len(self.times), **dict(self.counts),
                "selected_fraction_of_raw": self.counts["selected"]/self.counts["raw"] if self.counts["raw"] else None,
                "selected_leg_log_bps": distribution(self.leg_bps),
                "prior_scale_log_bps_on_bars": distribution(self.scales),
                "source_to_selection_hours": distribution(self.delays,HOUR),
                "raw_availability_to_selection_hours": distribution(self.evidence_delays,HOUR),
                "inter_selection_hours": distribution([g[0] for g in self.gaps],HOUR),
                "longest_inter_selection": [{"hours": d/HOUR,"start_utc":utc(a),"end_utc":utc(b)}
                    for d,a,b in sorted(self.gaps, reverse=True)[:5]],
                "longest_startup_or_tail": [{"kind": k,"hours":d/HOUR,"start_utc":utc(a),"end_utc":utc(b)}
                    for k,d,a,b in sorted(self.tail_gaps,key=lambda x:x[1],reverse=True)[:5]]}


class AdaptiveIndex(ExternalIndex):
    def __init__(self, view, engine_id, series):
        super().__init__(view, engine_id, series)
        p = ENGINES[engine_id]
        self.fingerprint = sha256((self.fingerprint+f":adaptive-v{VERSION}:{WINDOW}:{WARMUP}:{PROFILES[p]}").encode()).hexdigest()

    def project(self, start, end, cutoff):
        result = super().project(start,end,cutoff)
        p = ENGINES[self.engine_id]
        result.update(adaptive_version=VERSION, adaptive_profile=p, adaptive_window=WINDOW,
                      adaptive_warmup=WARMUP, adaptive_multiplier=PROFILES[p], selection_only=True)
        return result


def build(view, engine_id):
    from research_poc.smc.internal import bars_until
    if view.store.aggregation_version != 2:
        raise ValueError("V2 trade-aware geometry required")
    p = ENGINES[engine_id]
    series = {}
    for tf in WIDTHS:
        study, index = AdaptiveStudy(tf,p), AdaptiveSeries(tf,p)
        for bar in bars_until(view,tf,view.store.cutoff):
            raw, selected, state = study.update(bar)
            index.append_adaptive(bar,raw,selected,state)
        index.finish()
        series[tf] = index
    return AdaptiveIndex(view,engine_id,series)


def main():
    import argparse
    import json
    from research_poc.storage.configured import InspectionHistory
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--profile",choices=tuple(PROFILES)+("all",),default="all")
    a = p.parse_args()
    view = InspectionHistory()
    profiles = PROFILES if a.profile == "all" else (a.profile,)
    for profile in profiles:
        run = build(view,"adaptive-pw-"+profile)
        print(json.dumps({"engine_id":run.engine_id,**run.identity,
                          "profile":profile,"window":WINDOW,"warmup":WARMUP,
                          "multiplier":PROFILES[profile],
                          "timeframes":{tf:s.summary() for tf,s in run.series.items()},
                          "research_accepted":False},indent=2))


if __name__ == "__main__":
    main()
