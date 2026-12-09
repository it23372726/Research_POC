"""Adaptive SMC comparison: unchanged selected path, independent event projection."""
from dataclasses import asdict
from hashlib import sha256

from research_poc.engine.contracts import WIDTHS
from research_poc.smc.adaptive_legs import AdaptiveStudy, PROFILES, WINDOW, WARMUP, VERSION as PATH_VERSION
from research_poc.smc.adaptive_structure import AdaptiveStructure, VERSION
from research_poc.smc.adaptive_workspace import AdaptiveSeries, distribution, utc, HOUR
from research_poc.smc.external_workspace import ExternalIndex, level_wire, event_wire

ENGINES = {"adaptive-smc-" + p:p for p in PROFILES}


class StructureSeries(AdaptiveSeries):
    def __init__(self,tf,profile):
        super().__init__(tf,profile)
        self.event_gaps = []
        self.event_delays = []
        self.previous_event = None
        self.age = []
        self.started = None

    def append_structure(self,bar,raw,selected,path,state,events):
        super().append_adaptive(bar,raw,selected,path)
        t = bar.available_at_ms
        if "discontinuity" in state["diagnostics"]:
            self.started = None
            self.previous_event = None
        d = state["direction"]
        strong = state["strong"]
        levels = []
        if strong is not None:
            levels.append(level_wire(self.tf,strong,"strong",d))
        for side,r in state["references"].items():
            if strong is not None and (r["source_minute_ms"],r["price_units"])==(strong["source_minute_ms"],strong["price_units"]):
                continue
            continuation = d is not None and side==("high" if d=="bullish" else "low")
            levels.append(level_wire(self.tf,r,"weak" if continuation else "reference",
                                     d or ("bullish" if side=="high" else "bearish")))
        for side,r in state["context"].items():
            if any(x["source_minute_ms"]==r["source_minute_ms"] and x["price_units"]==str(r["price_units"]) for x in levels):
                continue
            levels.append(level_wire(self.tf,r,"context","bullish" if side=="high" else "bearish"))
        label,_,notes = self.states[-1]
        notes = notes + [self.tf.upper()+" SMC "+n for n in state["diagnostics"]]
        self.counts.update("structure_"+n for n in state["diagnostics"])
        self.counts["structure_phase_"+state["phase"]] += 1
        for item in events:
            e = item.event
            if e.confirmed_at_ms != t or e.timeframe != self.tf or (self.event_times and t<=self.event_times[-1]):
                raise ValueError("invalid adaptive event order")
            w = event_wire(e)
            w.update(adaptive_break_basis=item.basis,
                     reason="Adaptive active progression: completed close through "+
                            ("proven protection" if item.basis=="protected_level" else "previously selected reference"))
            self.events.append(w)
            self.event_times.append(t)
            self.counts["structure_"+e.kind] += 1
            self.counts["structure_"+e.kind+"_"+item.basis] += 1
            self.event_delays.append(t-e.level.qualified_at_ms)
            if self.previous_event is not None:
                self.event_gaps.append((t-self.previous_event,self.previous_event,t))
            self.previous_event = self.started = t
        if self.started is not None:
            self.age.append(t-self.started)
        self.states[-1] = (f"Adaptive {self.profile} SMC · {d or 'unresolved'} · {state['phase']}",levels,notes)

    def summary(self):
        return {**super().summary(),
                "structure_inter_break_hours":distribution([g[0] for g in self.event_gaps],HOUR),
                "structure_level_available_to_break_hours":distribution(self.event_delays,HOUR),
                "structure_max_age_hours":max(self.age,default=0)/HOUR,
                "structure_longest_inter_break":[{"hours":d/HOUR,"start_utc":utc(a),"end_utc":utc(b)}
                     for d,a,b in sorted(self.event_gaps,reverse=True)[:5]]}


class StructureIndex(ExternalIndex):
    def __init__(self,view,engine_id,series):
        super().__init__(view,engine_id,series)
        p = ENGINES[engine_id]
        self.fingerprint = sha256((self.fingerprint+f":adaptive-path-v{PATH_VERSION}:{WINDOW}:{WARMUP}:{PROFILES[p]}:smc-v{VERSION}").encode()).hexdigest()

    def project(self,start,end,cutoff):
        r = super().project(start,end,cutoff)
        p = ENGINES[self.engine_id]
        r.update(adaptive_version=PATH_VERSION,adaptive_structure_version=VERSION,
                 adaptive_profile=p,adaptive_window=WINDOW,adaptive_warmup=WARMUP,
                 adaptive_multiplier=PROFILES[p],selection_only=False)
        return r


def build(view,engine_id):
    from research_poc.smc.internal import bars_until
    if view.store.aggregation_version != 2:
        raise ValueError("V2 trade-aware geometry required")
    p=ENGINES[engine_id]
    series={}
    for tf in WIDTHS:
        study, machine, index = AdaptiveStudy(tf,p), AdaptiveStructure(tf,p), StructureSeries(tf,p)
        for bar in bars_until(view,tf,view.store.cutoff):
            raw,selected,path=study.update(bar)
            events=machine.update(bar,selected)
            index.append_structure(bar,raw,selected,path,machine.snapshot(),events)
        index.finish()
        series[tf]=index
    return StructureIndex(view,engine_id,series)


def main():
    import argparse
    import json
    from research_poc.storage.configured import InspectionHistory
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--profile",choices=tuple(PROFILES)+("all",),default="all")
    a=p.parse_args()
    view=InspectionHistory()
    for profile in PROFILES if a.profile=="all" else (a.profile,):
        run=build(view,"adaptive-smc-"+profile)
        print(json.dumps({"engine_id":run.engine_id,**run.identity,
                          "profile":profile,"timeframes":{tf:s.summary() for tf,s in run.series.items()},
                          "research_accepted":False},indent=2))


if __name__=="__main__":
    main()
