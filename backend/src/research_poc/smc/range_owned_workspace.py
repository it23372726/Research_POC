"""Full-history range-owned replay and separate 15M/4H audit."""
from collections import Counter
from dataclasses import asdict
from hashlib import sha256
from bisect import bisect_right

from research_poc.engine.contracts import WIDTHS
from research_poc.smc.external_workspace import ExternalIndex, SeriesIndex, level_wire, event_wire, swing_wire
from research_poc.smc.range_owned import RangeOwnedStudy, VERSION

ENGINES={"range-pw":"previous_wick","range-minute-pw":"minute_pw"}
HOUR=3600000


def scoped(tf,p,role,direction,scope,cid,owner,range_id,qualified=None):
    w=level_wire(tf,p,role,direction,qualified)
    w.update(cycle_scope=scope,cycle_id=cid,parent_cycle_id=owner,range_id=range_id)
    w["level_id"]=scope+":"+w["level_id"]+":"+cid
    return w


class RangeSeries(SeriesIndex):
    def __init__(self,tf):
        super().__init__(tf)
        self.counts=Counter()
        self.outer_id=self.inner_id=None
        self.range_id=None
        self.child_epoch=None
        self.last_break={}
        self.max_gap=Counter()
        self.range_start=None
        self.max_range_age=0
        self.child_breaks=0
        self.max_child_breaks=0
        self.range_with_breaks=0
        self.range_times=[]
        self.range_states=[]

    def append_owned(self,bar,raw,outer,inner,state):
        t=bar.available_at_ms
        if self.times and t<=self.times[-1]:
            raise ValueError("invalid owned index order")
        if self.first_open is None:
            self.first_open=bar.open_ms
        owner=state["range_id"]
        parent=state["parent"]
        child=state["child"]
        if "discontinuity" in parent["diagnostics"]:
            self.outer_id=None
            self.last_break.pop("external",None)
        if owner!=self.range_id:
            if self.range_id is not None:
                self.range_with_breaks+=int(self.child_breaks>0)
            self.range_id=owner
            self.child_breaks=0
            self.range_start=t if owner is not None else None
        if self.range_start is not None:
            self.max_range_age=max(self.max_range_age,t-self.range_start)
        if child is None or state["child_epoch"]!=self.child_epoch:
            self.inner_id=None
            self.last_break.pop("internal",None)
        self.child_epoch=state["child_epoch"]
        self.counts.update(state["diagnostics"])
        self.counts["parent_qualified_bars"]+=int(owner is not None)
        self.counts["child_active_bars"]+=int(child is not None)
        for scope,events in (("external",outer),("internal",inner)):
            for e in events:
                if e.confirmed_at_ms!=t or e.timeframe!=self.tf:
                    raise ValueError("invalid range event")
                old=self.outer_id if scope=="external" else self.inner_id
                parent_id=None if scope=="external" else state["parent_cycle_id"]
                rid=None if scope=="external" else owner
                eid=e.event_id if scope=="external" else f"{owner}:child:{self.child_epoch}:{e.event_id}"
                w=event_wire(e)
                w.update(event_id=eid,cycle_scope=scope,closed_cycle_id=old,next_cycle_id=eid,
                         parent_cycle_id=parent_id,range_id=rid,
                         transition_reclaim=e.kind=="Failed CHoCH",
                         reason=("Unchanged parent Swing Structure" if scope=="external"
                                 else "Range-owned internal Swing Structure"))
                role=("initial" if scope=="internal" and e.kind in ("initial_break","Initial Reset")
                      else "transition" if scope=="internal" and e.kind=="CHoCH" else "strong")
                w["promoted"]=scoped(self.tf,asdict(e.protection),role,e.direction,scope,eid,parent_id,rid)
                self.events.append(w)
                self.event_times.append(t)
                self.counts[scope+"_"+e.kind]+=1
                if scope in self.last_break:
                    self.max_gap[scope]=max(self.max_gap[scope],t-self.last_break[scope])
                self.last_break[scope]=t
                if scope=="external":
                    self.outer_id=eid
                else:
                    self.inner_id=eid
                    self.child_breaks+=1
                    self.max_child_breaks=max(self.max_child_breaks,self.child_breaks)
        levels=[]
        labels=[]
        for scope,s,cid,parent_id,rid in (("external",parent,self.outer_id,None,None),
                ("internal",child,self.inner_id,state["parent_cycle_id"],owner)):
            if s is None:
                labels.append("internal: waiting for contained range")
                continue
            labels.append(f"{scope}: {s['direction'] or 'unresolved'} · {s['phase']}")
            self.counts[scope+"_phase_"+s["phase"]]+=1
            if cid is None:
                continue
            for role in ("strong","weak"):
                if s[role] is not None:
                    display=role
                    if scope=="internal" and role=="strong" and s["phase"] in ("initial","transition"):
                        display=s["phase"]
                    levels.append(scoped(self.tf,s[role],display,s["direction"],scope,cid,parent_id,rid))
            if s["impulse"] is not None and s["weak"] is None:
                p=s["impulse"]
                levels.append(scoped(self.tf,p,"developing",s["direction"],scope,cid,parent_id,rid,
                                     p["origin_ms"]+WIDTHS[self.tf]))
        notes=[self.tf.upper()+" "+n for n in state["diagnostics"]]
        notes.extend(self.tf.upper()+" parent "+n for n in parent["diagnostics"])
        if child:
            notes.extend(self.tf.upper()+" internal "+n for n in child["diagnostics"])
        if owner:
            notes.append(f"{self.tf.upper()} range {owner}; available {state['range_available_at_ms']}")
        self.times.append(t)
        compact=(" | ".join(labels),levels,notes)
        self.states.append(self.states[-1] if self.states and self.states[-1]==compact else compact)
        if not self.range_states or self.range_states[-1]!=owner:
            self.range_times.append(t)
            self.range_states.append(owner)
        for s in raw:
            if self.swing_sources and s.source_minute_ms<=self.swing_sources[-1]:
                raise ValueError("nonchronological parent raw swing")
            self.swings.append(swing_wire(s))
            self.swing_sources.append(s.source_minute_ms)

    def owner_at(self,t):
        i=bisect_right(self.range_times,t)-1
        return self.range_states[i] if i>=0 else None

    def summary(self):
        return {"rows":len(self.times),**dict(self.counts),
                "ranges_with_internal_breaks":self.range_with_breaks+int(self.child_breaks>0),
                "max_internal_breaks_per_range":self.max_child_breaks,
                "max_parent_range_age_hours":self.max_range_age/HOUR,
                "max_inter_break_hours_same_segment":{s:self.max_gap[s]/HOUR for s in ("external","internal")}}


class RangeIndex(ExternalIndex):
    def __init__(self,view,engine_id,series):
        super().__init__(view,engine_id,series)
        self.fingerprint=sha256((self.fingerprint+f":range-v{VERSION}").encode()).hexdigest()

    def project(self,start,end,cutoff):
        r=super().project(start,end,cutoff)
        # 15M never resets because 4H changes. Associate the 4H context
        # actually available at the event close, including simultaneous close.
        r["events"]=[{**e,"context4h_range_id":self.series["4h"].owner_at(e["confirmed_at_ms"])}
                     if e["timeframe"]=="15m" else e for e in r["events"]]
        r.update(range_version=VERSION,cycle_version=1)
        return r


def build(view,engine_id):
    from research_poc.smc.internal import bars_until
    from research_poc.smc.minute_pw import MinuteCursor
    from research_poc.smc.swing_review import minute_history
    if view.store.aggregation_version!=2:
        raise ValueError("V2 trade-aware geometry required")
    method=ENGINES[engine_id]
    series={}
    for tf in WIDTHS:
        reader=MinuteCursor(minute_history(view,0,view.store.cutoff)).read if method=="minute_pw" else None
        study=RangeOwnedStudy(tf,method,reader)
        index=RangeSeries(tf)
        for bar in bars_until(view,tf,view.store.cutoff):
            raw,outer,inner,state=study.update(bar)
            index.append_owned(bar,raw,outer,inner,state)
        series[tf]=index
    return RangeIndex(view,engine_id,series)


def main():
    import argparse,json
    from research_poc.storage.configured import InspectionHistory
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--method",choices=("pw","minute-pw","all"),default="pw")
    a=p.parse_args()
    view=InspectionHistory()
    for method in ("pw","minute-pw") if a.method=="all" else (a.method,):
        r=build(view,"range-"+method)
        print(json.dumps({"engine_id":r.engine_id,**r.identity,
                          "timeframes":{tf:s.summary() for tf,s in r.series.items()},
                          "research_accepted":False},indent=2))


if __name__=="__main__":
    main()
