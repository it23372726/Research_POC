"""V12.1.3 Goal 1 Primary 4H candidate; NOT Pine parity certified.

Symmetric controller from Pine lines 1580–2451. Shared evidence is mutated
after internal 15m processing. Reference failed-CHoCH restoration is explicit
and distinguishable from BOS provenance. No Goal 2.
"""
from dataclasses import dataclass, asdict
from math import isfinite

from research_poc.engine.contracts import M15,H4,CompletedCandle
from research_poc.engine.reference15 import Reference15,Settings,START


@dataclass(frozen=True)
class PrimarySettings:
    hybrid: bool=True
    candidate_depth: float=.15
    confirmed_depth: float=.30
    break_k: float=.15

    def __post_init__(self):
        if type(self.hybrid) is not bool:
            raise ValueError("invalid pullback mode")
        for value,lo,hi in ((self.candidate_depth,.05,1.5),(self.confirmed_depth,.10,2),(self.break_k,0,1)):
            if type(value) not in (int,float) or not isfinite(value) or not lo<=value<=hi:
                raise ValueError("invalid primary setting")


@dataclass(frozen=True)
class Point:
    price_units: int
    origin_ms: int
    source_minute_ms: int | None
    geometry: str="observed_wick"


@dataclass(frozen=True)
class Level:
    point: Point
    qualified_at_ms: int
    provenance: str


@dataclass
class Geometry:
    point: Point
    close_units: int

    def update(self,point,close,side):
        wick_change=side*point.price_units>side*self.point.price_units
        close_change=side*close>side*self.close_units
        if wick_change:
            self.point=point
        if close_change:
            self.close_units=close
        return wick_change,close_change


def point(bar,side):
    return Point(bar.high_units,bar.open_ms,bar.high_source_ms) if side==1 else Point(bar.low_units,bar.open_ms,bar.low_source_ms)


def reset_evidence(ev):
    ev.bull=ev.bear=0.
    ev.direction=0


def clear_side(ev,side):
    if side==1:
        ev.bull=0.
    else:
        ev.bear=0.


def score(ev,side):
    return ev.bull if side==1 else ev.bear


def event_is(event,kind,side):
    return event is not None and event.kind==kind and event.direction==side


class Primary4:
    def __init__(self,settings:Settings,primary=PrimarySettings()):
        self.settings=settings
        self.primary=primary
        self.direction=0
        self.phase=0
        self.ready=False
        self.leg=0
        self.cycle="idle"
        self.revision=0
        self.priming=None
        self.protected=None
        self.reclaim=None
        self.transition_extreme=None
        self.transition_at=None
        self.impulse=None
        self.candidate=None
        self.weak=None
        self.pullback=None
        self.recovery=None
        self.anchor=None
        self.candidate_start=None
        self.candidate_scale=None
        self.structural_seen=False
        self.progress=0
        self.progress_close=None
        self.recovery_start=None
        self.recovery_progress=0
        self.recovery_failure_close=None
        self.leg_start=None

    def start_impulse(self,side,geometry,t,ev):
        self.leg=side
        self.leg_start=t
        self.cycle="impulse"
        self.impulse=geometry
        self.candidate=self.weak=self.pullback=self.recovery=None
        self.anchor=self.candidate_start=self.candidate_scale=None
        self.structural_seen=False
        self.progress=0
        self.progress_close=None
        self.recovery_start=None
        self.recovery_progress=0
        self.recovery_failure_close=None
        self.revision+=1
        reset_evidence(ev)

    def revoke(self,bar,ev):
        d=self.leg
        keep=self.candidate or self.impulse
        g=Geometry(point(bar,d),bar.close_units)
        if keep:
            g.update(keep.point,keep.close_units,d)
        self.start_impulse(d,g,bar.open_ms,ev)

    def confirm_pullback(self,bar,ev):
        self.cycle="pullback"
        self.weak=Level(self.candidate.point,bar.available_at_ms,"qualified_pullback_weak")
        self.revision+=1
        clear_side(ev,self.leg)

    def return_pullback(self,ev):
        self.cycle="pullback"
        self.recovery=None
        self.recovery_start=None
        self.recovery_progress=0
        self.recovery_failure_close=None
        self.revision+=1
        reset_evidence(ev)

    def snapshot_target(self):
        return self.leg,self.weak,self.revision

    def on15(self,bar,event,ev,noise,vol):
        """No 4h events here. Current 15m wick is available at its close."""
        d=self.leg
        t=bar.open_ms
        if event is not None and event.kind=="Failed CHoCH" and d and not self.phase:
            if event.direction==-d and self.anchor is not None and (
                event.transition_anchor_ms is None or self.anchor==event.transition_anchor_ms):
                if self.cycle in ("candidate","pullback","recovery"):
                    self.revoke(bar,ev)
                elif self.cycle=="impulse":
                    self.anchor=None
                return
            if event.direction==d and self.cycle=="recovery":
                self.return_pullback(ev)
                return
        if not d:
            if event is not None and event.kind=="BOS" and event.promoted is not None and event.promoted.provenance=="bos_strong":
                w=event.promoted.wick
                self.priming=Level(Point(w.units,w.bar_ms,w.minute_ms),bar.available_at_ms,"15m_bos_seed")
                self.start_impulse(event.direction,Geometry(point(bar,event.direction),bar.close_units),t,ev)
            return
        close=bar.close_units
        noise=max(self.settings.tick,noise)
        macro=max(4*noise,vol if vol is not None else 0.)
        opposite=event_is(event,"CHoCH",-d)
        same=event_is(event,"CHoCH",d)
        if self.cycle=="impulse":
            if opposite:
                self.anchor=t
            depth=d*(self.impulse.close_units-close)/100
            hybrid_start=(opposite or score(ev,-d)>=self.settings.candidate_evidence) and depth>=self.primary.candidate_depth*macro
            if (not self.primary.hybrid and opposite) or (self.primary.hybrid and hybrid_start):
                self.cycle="candidate"
                self.candidate=Geometry(self.impulse.point,self.impulse.close_units)
                self.pullback=Geometry(point(bar,-d),close)
                self.candidate_start=t
                self.candidate_scale=macro
                self.structural_seen=opposite or (self.anchor is not None and self.anchor>=self.leg_start)
                self.progress=0
                self.progress_close=close
                if not self.primary.hybrid:
                    self.confirm_pullback(bar,ev)
            else:
                _,new_close=self.impulse.update(point(bar,d),close,d)
                if new_close:
                    clear_side(ev,-d)
                    if self.primary.hybrid:
                        self.anchor=None
        elif self.cycle=="candidate":
            if d*(close-self.candidate.close_units)<=0:
                self.candidate.update(point(bar,d),self.candidate.close_units,d)
            self.pullback.update(point(bar,-d),close,-d)
            if d*(close-self.progress_close)<0:
                self.progress+=1
                self.progress_close=close
            if d*(close-self.candidate.close_units)/100>max(self.settings.tick,.15*noise):
                self.revoke(bar,ev)
            else:
                if opposite and t>self.candidate_start:
                    self.structural_seen=True
                    self.anchor=t
                depth=d*(self.candidate.close_units-self.pullback.close_units)/100
                bos_support=event_is(event,"BOS",-d) and t>self.candidate_start
                evidence_ok=score(ev,-d)>=max(self.settings.candidate_evidence,self.settings.confirm_evidence)
                depth_ok=depth>=max(self.primary.candidate_depth,self.primary.confirmed_depth)*self.candidate_scale
                if self.structural_seen and depth_ok and evidence_ok and (self.progress>=2 or bos_support):
                    self.confirm_pullback(bar,ev)
        elif self.cycle in ("pullback","recovery"):
            changed,close_changed=self.pullback.update(point(bar,-d),close,-d)
            if changed:
                self.revision+=1
            if self.cycle=="pullback":
                if close_changed:
                    clear_side(ev,d)
                if same and t>self.candidate_start:
                    self.cycle="recovery"
                    self.recovery=Geometry(point(bar,d),close)
                    self.recovery_start=t
                    self.recovery_progress=0
                    self.recovery_failure_close=close
                    reset_evidence(ev)
            else:
                self.recovery.update(point(bar,d),close,d)
                if d*(close-self.recovery_failure_close)<0:
                    self.recovery_progress+=1
                    self.recovery_failure_close=close
                structural_failure=event is not None and event.kind in ("BOS","CHoCH") and event.direction==-d and t>self.recovery_start
                sequential_failure=score(ev,-d)>=max(self.settings.candidate_evidence,self.settings.confirm_evidence) and self.recovery_progress>=2
                if structural_failure or (self.primary.hybrid and sequential_failure):
                    self.return_pullback(ev)
        if self.phase:
            p=point(bar,self.phase)
            if self.transition_extreme is None or self.phase*p.price_units>self.phase*self.transition_extreme.price_units:
                self.transition_extreme=p

    def close4(self,bars,snapshot,prior_vol,ev):
        """Finalize exactly 16 consecutive 15m slots, using prior 4h volatility."""
        if len(bars)!=16 or bars[0].open_ms%H4 or any(
            b.timeframe!="15m" or not b.complete or b.open_ms!=bars[0].open_ms+i*M15
            for i,b in enumerate(bars)):
            raise ValueError("4h confirmation requires 16 unique complete slots")
        t=bars[-1].available_at_ms
        if prior_vol is None:
            return None
        h=point(max(bars,key=lambda b:b.high_units),1)
        l=point(min(bars,key=lambda b:b.low_units),-1)
        c=bars[-1].close_units
        buf=max(self.settings.tick,self.primary.break_k*max(self.settings.tick,prior_vol))
        def broke(level,side):
            return level is not None and side*(c-level.point.price_units)/100>buf
        def emit(kind,side,level,promoted=None,anchor=None):
            return {"timeframe":"4h","kind":kind,"direction":side,"at_ms":t,
                    "trigger_open_ms":t-H4,"broken":asdict(level),
                    "promoted":asdict(promoted) if promoted else None,
                    "transition_anchor_ms":anchor}
        if not self.ready and not self.phase and self.leg and broke(self.priming,-self.leg):
            # Reference priming reset does not reset the internal parser.
            revision=self.revision+1
            self.__init__(self.settings,self.primary)
            self.revision=revision
            reset_evidence(ev)
            return None
        if not self.phase and self.direction and broke(self.protected,-self.direction):
            d=-self.direction
            broken=self.protected
            old=self.weak
            if old is None and (self.candidate or self.impulse):
                old=Level((self.candidate or self.impulse).point,t,"transition_reference")
            self.reclaim=old
            self.protected=None
            self.phase=d
            self.transition_at=t
            self.transition_extreme=h if d==1 else l
            self.start_impulse(d,Geometry(self.transition_extreme,c),self.transition_extreme.origin_ms,ev)
            return emit("CHoCH",d,broken,anchor=t)
        if self.phase and broke(self.reclaim,-self.phase):
            attempted=self.phase
            broken=self.reclaim
            anchor=self.transition_at
            candidate=h if attempted==1 else l
            extreme=self.transition_extreme
            if extreme is None or attempted*candidate.price_units>attempted*extreme.price_units:
                extreme=candidate
            # Preserve reference behavior, but never mislabel as BOS-proven.
            self.protected=Level(extreme,t,"failed_choch_reclaim")
            self.direction=-attempted
            self.phase=0
            self.reclaim=self.transition_extreme=self.transition_at=None
            g=h if self.direction==1 else l
            self.start_impulse(self.direction,Geometry(g,c),g.origin_ms,ev)
            return emit("Failed CHoCH",attempted,broken,self.protected,anchor)
        snap_leg,snap_weak,_snap_revision=snapshot
        if (self.cycle in ("pullback","recovery") and self.leg==snap_leg and
            snap_weak is not None and self.weak==snap_weak and self.pullback is not None and
            snap_weak.qualified_at_ms<=bars[-1].open_ms and broke(snap_weak,self.leg)):
            d=self.leg
            promoted=Level(self.pullback.point,t,"bos_strong")
            self.protected=promoted
            self.direction=d
            self.ready=True
            self.phase=0
            self.priming=self.reclaim=self.transition_extreme=self.transition_at=None
            # Reference fallback is close-only synthetic geometry, not a wick.
            next_geometry=self.recovery or Geometry(Point(c,t,None,"close_seed"),c)
            self.start_impulse(d,next_geometry,t,ev)
            return emit("BOS",d,snap_weak,promoted)
        return None

    def state(self):
        def encode(x):
            return asdict(x) if x is not None else None
        return {"ready":self.ready,"direction":self.direction,"phase":self.phase,
                "leg":self.leg,"cycle":self.cycle,"revision":self.revision,
                "weak":encode(self.weak),"protected":encode(self.protected),
                "priming":encode(self.priming),"reclaim":encode(self.reclaim),
                "impulse":encode(self.impulse),"candidate":encode(self.candidate),
                "pullback":encode(self.pullback),"recovery":encode(self.recovery),
                "anchor_ms":self.anchor,"transition_at_ms":self.transition_at,
                "candidate_scale":self.candidate_scale,"candidate_start_ms":self.candidate_start,
                "counter_progress":self.progress,"structural_seen":self.structural_seen,
                "transition_extreme":encode(self.transition_extreme),"leg_start_ms":self.leg_start,
                "recovery_start_ms":self.recovery_start,"recovery_progress":self.recovery_progress}


class CombinedCandidate:
    """One chronological pass. Keep legacy 15M-only candidate unchanged."""
    def __init__(self,settings,primary=PrimarySettings(),*,start_ms=START):
        self.internal=Reference15(settings,start_ms=start_ms)
        self.primary=Primary4(settings,primary)
        self.block=[]

    def step(self,bar:CompletedCandle):
        tr=self.internal.step(bar)
        event=None
        if tr["ready"]:
            if self.block and self.block[0].open_ms//H4!=bar.open_ms//H4:
                self.block=[]
            snap=self.primary.snapshot_target()
            self.primary.on15(bar,tr["event"],self.internal.evidence,tr["noise_before"],tr["vol4_before"])
            self.block.append(bar)
            if bar.available_at_ms%H4==0:
                if len(self.block)==16:
                    event=self.primary.close4(self.block,snap,tr["vol4_before"],self.internal.evidence)
                self.block=[]
        tr["primary"]=self.primary.state()
        tr["primary_event"]=event
        tr["shared_evidence_after"]=asdict(self.internal.evidence)
        return tr
