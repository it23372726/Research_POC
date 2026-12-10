"""Versioned V2 lifecycle overlay; same path inputs as Adaptive SMC V1."""
from dataclasses import asdict
from hashlib import sha256

from research_poc.engine.contracts import WIDTHS
from research_poc.smc.adaptive_legs import AdaptiveStudy, PROFILES, WINDOW, WARMUP, VERSION as PATH_VERSION
from research_poc.smc.adaptive_lifecycle import AdaptiveLifecycle, VERSION
from research_poc.smc.adaptive_workspace import AdaptiveSeries, distribution, utc, HOUR
from research_poc.smc.external_workspace import ExternalIndex, level_wire

ENGINES = {"adaptive-smc-v2-"+p:p for p in PROFILES}


def protection_role(phase):
    return {"initial":"initial","transition":"transition","confirmed":"strong"}[phase]


class LifecycleSeries(AdaptiveSeries):
    def __init__(self,tf,profile):
        super().__init__(tf,profile)
        self.primary_gaps = []
        self.reference_gaps = []
        self.primary_delays = []
        self.last_primary = self.last_any = None
        self.max_primary_age = 0

    def append_lifecycle(self,bar,raw,selected,path,state,events):
        super().append_adaptive(bar,raw,selected,path)
        t = bar.available_at_ms
        if "discontinuity" in state["diagnostics"]:
            self.last_primary = self.last_any = None
        phase, d = state["phase"],state["direction"]
        levels=[]
        def add(p,role,direction):
            if p and not any(x["source_minute_ms"]==p["source_minute_ms"]
                             and x["price_units"]==str(p["price_units"]) for x in levels):
                levels.append(level_wire(self.tf,p,role,direction))
        if state["strong"]:
            add(state["strong"],protection_role(phase),d)
        add(state["continuation_target"],"weak",d)
        for side,r in state["references"].items():
            add(r,"reference","bullish" if side=="high" else "bearish")
        for side,r in state["context"].items():
            add(r,"context","bullish" if side=="high" else "bearish")
        _,_,notes=self.states[-1]
        notes=notes+[self.tf.upper()+" V2 "+n for n in state["diagnostics"]]
        notes.append(f"{self.tf.upper()} last confirmed {state['confirmed_direction'] or 'none'}; phase {d or 'none'} / {phase}; active {state['active_direction'] or 'none'}")
        self.counts.update("structure_"+n for n in state["diagnostics"])
        self.counts["structure_phase_"+phase]+=1
        for item in events:
            e=item.event
            if e.confirmed_at_ms!=t or e.timeframe!=self.tf or (self.event_times and t<=self.event_times[-1]):
                raise ValueError("invalid lifecycle event order")
            promoted=(level_wire(self.tf,asdict(e.protection),protection_role(item.after),e.direction)
                      if e.protection is not None else None)
            w={"event_id":e.event_id,"kind":e.kind,"timeframe":e.timeframe,
               "direction":"above" if e.direction=="bullish" else "below",
               "level_price_units":str(e.level.price_units),"origin_ms":e.level.origin_ms,
               "source_minute_ms":e.level.source_minute_ms,"qualified_at_ms":e.level.qualified_at_ms,
               "confirmed_at_ms":t,"trigger_open_ms":e.trigger_open_ms,
               "provenance":"external_swing","promoted":promoted,"adaptive_break_basis":item.basis,
               "lifecycle_before":item.before,"lifecycle_after":item.after,
               "confirmed_before":item.confirmed_before,"confirmed_after":item.confirmed_after,
               "phase_direction_before":item.phase_direction_before,"phase_direction_after":item.phase_direction_after,
               "reason":"Adaptive lifecycle: "+("active reference only; primary unchanged" if e.kind=="Reference Break"
                        else "phase-owned close-confirmed break")}
            self.events.append(w)
            self.event_times.append(t)
            self.counts["structure_"+e.kind]+=1
            if self.last_any is not None:
                self.reference_gaps.append(t-self.last_any)
            self.last_any=t
            if e.kind!="Reference Break":
                if self.last_primary is not None:
                    self.primary_gaps.append((t-self.last_primary,self.last_primary,t))
                self.last_primary=t
                self.primary_delays.append(t-e.level.qualified_at_ms)
        if self.last_primary is not None:
            self.max_primary_age=max(self.max_primary_age,t-self.last_primary)
        self.states[-1]=(f"Adaptive {self.profile} V2 · {d or 'unresolved'} · {phase}",levels,notes)

    def summary(self):
        return {**super().summary(),
                "primary_inter_break_hours":distribution([g[0] for g in self.primary_gaps],HOUR),
                "any_inter_break_hours":distribution(self.reference_gaps,HOUR),
                "primary_level_available_to_break_hours":distribution(self.primary_delays,HOUR),
                "max_primary_age_hours":self.max_primary_age/HOUR,
                "longest_primary_gaps":[{"hours":d/HOUR,"start_utc":utc(a),"end_utc":utc(b)}
                       for d,a,b in sorted(self.primary_gaps,reverse=True)[:5]]}


class LifecycleIndex(ExternalIndex):
    def __init__(self,view,engine_id,series):
        super().__init__(view,engine_id,series)
        p=ENGINES[engine_id]
        self.fingerprint=sha256((self.fingerprint+f":adaptive-path-v{PATH_VERSION}:{WINDOW}:{WARMUP}:{PROFILES[p]}:smc-v{VERSION}").encode()).hexdigest()

    def project(self,start,end,cutoff):
        r=super().project(start,end,cutoff)
        p=ENGINES[self.engine_id]
        r.update(adaptive_version=PATH_VERSION,adaptive_structure_version=VERSION,
                 adaptive_profile=p,adaptive_window=WINDOW,adaptive_warmup=WARMUP,
                 adaptive_multiplier=PROFILES[p],selection_only=False)
        return r


def build(view,engine_id):
    from research_poc.smc.internal import bars_until
    if view.store.aggregation_version!=2:
        raise ValueError("V2 trade-aware geometry required")
    p=ENGINES[engine_id]
    series={}
    for tf in WIDTHS:
        study,machine,index=AdaptiveStudy(tf,p),AdaptiveLifecycle(tf,p),LifecycleSeries(tf,p)
        for bar in bars_until(view,tf,view.store.cutoff):
            raw,selected,path=study.update(bar)
            events=machine.update(bar,selected)
            index.append_lifecycle(bar,raw,selected,path,machine.snapshot(),events)
        index.finish()
        series[tf]=index
    return LifecycleIndex(view,engine_id,series)


def main():
    import argparse
    import json
    from research_poc.storage.configured import InspectionHistory
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--profile",choices=tuple(PROFILES)+("all",),default="fine")
    a=p.parse_args()
    view=InspectionHistory()
    for profile in PROFILES if a.profile=="all" else (a.profile,):
        run=build(view,"adaptive-smc-v2-"+profile)
        print(json.dumps({"engine_id":run.engine_id,**run.identity,"profile":profile,
                          "timeframes":{tf:s.summary() for tf,s in run.series.items()},
                          "research_accepted":False},indent=2))


if __name__=="__main__":
    main()
