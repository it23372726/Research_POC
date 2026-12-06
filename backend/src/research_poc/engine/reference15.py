"""V12.1.3 15M reference-port candidate. Not Pine parity-certified.

Source functions: 556–653, 886–1098, 1100–1566, 2456–2580.
Prices retain integer units; volatility arithmetic is float USDT.
No chart, API, or storage imports. The 4H Goal 1 parser is not here.
"""
from copy import deepcopy
from dataclasses import dataclass, field, replace
from math import isfinite

from research_poc.engine.contracts import CompletedCandle, M15, H4

START = 1714521600000
SOURCE_SHA256 = "d08854131eaa14ba186f309480414178f487975e4dd856c86f15ec6a7c06f817"


@dataclass(frozen=True)
class Settings:
    tick_units: int  # explicit reference instrument tick in stored cents
    noise_length: int = 32
    atr15_length: int = 14
    atr4_length: int = 14
    swing_k: float = 1.25
    break_k: float = .12
    candidate_evidence: float = 1.75
    confirm_evidence: float = 4.0

    def __post_init__(self):
        if type(self.tick_units) is not int or self.tick_units <= 0:
            raise ValueError("explicit positive tick units required")
        for value, lo, hi in ((self.noise_length,8,128),(self.atr15_length,5,50),(self.atr4_length,5,50)):
            if type(value) is not int or not lo <= value <= hi:
                raise ValueError("invalid reference length")
        for value, lo, hi in ((self.swing_k,.5,4),(self.break_k,0,.75),
                              (self.candidate_evidence,.5,5),(self.confirm_evidence,1,8)):
            if type(value) not in (int,float) or not isfinite(value) or not lo <= value <= hi:
                raise ValueError("invalid reference parameter")

    @property
    def tick(self):
        return self.tick_units / 100


@dataclass
class Noise:
    prev: float | None = None
    value: float | None = None
    samples: int = 0

    def ready(self, settings):
        return self.samples >= min(16,settings.noise_length)

    def update(self,c,settings):
        if self.prev is not None:
            move=max(settings.tick,abs(c-self.prev))
            alpha=2/(settings.noise_length+1)
            self.value=move if self.value is None else alpha*min(move,3*self.value)+(1-alpha)*self.value
            self.samples+=1
        self.prev=c


@dataclass
class ATR:
    count: int = 0
    total: float = 0.0
    value: float | None = None
    prev: float | None = None

    def update(self,h,l,c,length):
        tr=h-l if self.prev is None else max(h-l,abs(h-self.prev),abs(l-self.prev))
        if self.count<length:
            self.total+=tr
            self.count+=1
            if self.count==length:
                self.value=self.total/length
        else:
            self.value=(self.value*(length-1)+tr)/length
        self.prev=c


@dataclass
class Evidence:
    bull: float=0.0
    bear: float=0.0
    direction: int=0

    def update(self,delta,scale,settings):
        z=max(-5.,min(5.,delta/max(settings.tick,scale)))
        self.bull=min(20.,max(0.,self.bull+z-.10))
        self.bear=min(20.,max(0.,self.bear-z-.10))
        threshold=max(settings.candidate_evidence,settings.confirm_evidence)
        if self.bull>=threshold and self.bull>self.bear:
            self.direction=1
        elif self.bear>=threshold and self.bear>self.bull:
            self.direction=-1


@dataclass(frozen=True)
class Wick:
    units: int
    bar_ms: int
    minute_ms: int


def wick(bar,side):
    return Wick(bar.high_units,bar.open_ms,bar.high_source_ms) if side==1 else Wick(
        bar.low_units,bar.open_ms,bar.low_source_ms)


def more(a,b,side):
    return b is None or side*a>side*b


@dataclass
class Geometry:
    close: int | None=None
    wick: Wick | None=None

    def update(self,bar,side):
        if more(bar.close_units,self.close,side):
            self.close=bar.close_units
        w=wick(bar,side)
        if self.wick is None or more(w.units,self.wick.units,side):
            self.wick=w


@dataclass(frozen=True)
class Pivot:
    side: int
    close_units: int
    wick: Wick
    qualified_bar_ms: int
    counter_close: int | None=None
    counter_wick: Wick | None=None
    provenance: str="raw"

    @property
    def qualified_at_ms(self):
        return self.qualified_bar_ms+M15


@dataclass
class Candidate:
    close: int
    wick: Wick
    threshold: float

    def update(self,bar,side,distance):
        if more(bar.close_units,self.close,side):
            self.close=bar.close_units
            self.threshold=distance
        w=wick(bar,side)
        if more(w.units,self.wick.units,side):
            self.wick=w


class DirectionalChange:
    """Separate close topology, exact wick and post-final-wick geometry."""
    def __init__(self):
        self.mode=0
        self.boot={}
        self.extreme=None
        self.counter=Geometry()

    def candidate(self,bar,side,distance):
        return Candidate(bar.close_units,wick(bar,side),distance)

    def reset(self,bar,distance):
        self.mode=0
        self.boot={side:self.candidate(bar,side,distance) for side in (1,-1)}
        self.extreme=None
        self.counter=Geometry()

    def start_run(self,bar,side,distance):
        self.mode=side
        self.extreme=self.candidate(bar,side,distance)
        self.counter=Geometry()

    @staticmethod
    def reverses(bar,candidate,side):
        return side*(candidate.close/100-bar.close_units/100)>=candidate.threshold

    def update(self,bar,distance):
        if not self.boot:
            self.reset(bar,distance)
            return None
        if self.mode==0:
            # Reference priority: qualify LOW before HIGH if both qualify.
            for side in (-1,1):
                candidate=self.boot[side]
                if self.reverses(bar,candidate,side):
                    w=wick(bar,side)
                    p=Pivot(side,candidate.close,w if more(w.units,candidate.wick.units,side) else candidate.wick,bar.open_ms)
                    self.start_run(bar,-side,distance)
                    return p
            for side in (1,-1):
                self.boot[side].update(bar,side,distance)
            return None
        side=self.mode
        e=self.extreme
        w=wick(bar,side)
        new_wick=more(w.units,e.wick.units,side)
        if self.reverses(bar,e,side):
            counter=Geometry(bar.close_units,None) if new_wick else deepcopy(self.counter)
            if not new_wick:
                counter.update(bar,-side)
            p=Pivot(side,e.close,w if new_wick else e.wick,bar.open_ms,counter.close,counter.wick)
            self.start_run(bar,-side,distance)
            return p
        e.update(bar,side,distance)
        if new_wick:
            # The close is after the new wick; opposite wick ordering is unknown.
            self.counter=Geometry(bar.close_units,None)
        else:
            self.counter.update(bar,-side)
        return None


@dataclass(frozen=True)
class Event:
    kind: str
    direction: int
    broken: Pivot
    trigger_bar_ms: int
    promoted: Pivot | None=None
    transition_anchor_ms: int | None=None

    @property
    def confirmed_at_ms(self):
        return self.trigger_bar_ms+M15


@dataclass
class Internal:
    direction: int=0
    phase: int=0  # attempted direction; prior direction stays until BOS
    confirmed: bool=False
    boot: dict=field(default_factory=dict)
    last: dict=field(default_factory=dict)
    weak: dict=field(default_factory=dict)
    protected: dict=field(default_factory=dict)
    pullback_pivots: dict=field(default_factory=dict)
    pullback: dict=field(default_factory=dict)
    legs: dict=field(default_factory=dict)
    priming: Pivot | None=None
    reclaim: Pivot | None=None
    transition_start: int | None=None

    def clear_geometry(self):
        self.pullback_pivots.clear()
        self.pullback.clear()
        self.legs.clear()

    def reset(self):
        self.__dict__.update(Internal().__dict__)

    def on_pivot(self,p):
        if p is None:
            return
        side=p.side
        active=self.phase or self.direction
        self.last[side]=p
        if active==0:
            old=self.boot.get(side)
            if old is None or more(p.wick.units,old.wick.units,side):
                self.boot[side]=replace(p,provenance="bootstrap")
                self.last[side]=self.boot[side]
        elif side==active:
            old=self.weak.get(side)
            if old is None or more(p.wick.units,old.wick.units,side):
                self.weak[side]=replace(p,provenance="weak")
                self.last[side]=self.weak[side]
                self.pullback_pivots.pop(-side,None)
                self.pullback[-side]=Geometry(p.counter_close,p.counter_wick)
        elif self.phase==0 or active in self.weak:
            old=self.pullback_pivots.get(side)
            if old is None or more(p.wick.units,old.wick.units,side):
                self.pullback_pivots[side]=p

    def geometry(self,bar):
        active=self.phase or self.direction
        if not active:
            return
        self.legs.setdefault(active,Geometry()).update(bar,active)
        w=self.weak.get(active)
        if w is not None and w.qualified_bar_ms<bar.open_ms:
            self.pullback.setdefault(-active,Geometry()).update(bar,-active)

    def detect(self,pre,bar,buffer):
        t=bar.open_ms
        def breaks(p,side):
            if p is None:
                return False
            c,level=bar.close_units/100,p.wick.units/100
            return c>level+buffer if side==1 else c<level-buffer

        def bos(side):
            target=pre.weak.get(side)
            origin=pre.pullback.get(-side)
            if (target is None or target.provenance!="weak" or origin is None or
                    origin.close is None or origin.wick is None or not breaks(target,side)):
                return None
            promoted=Pivot(-side,origin.close,origin.wick,t,provenance="bos_strong")
            self.direction=side
            self.confirmed=True
            self.priming=None
            if pre.phase:
                self.phase=0
                self.reclaim=None
                self.transition_start=None
                self.protected={-side:promoted}
                self.weak.clear()
                self.clear_geometry()
            else:
                self.protected[-side]=promoted
                self.weak.pop(side,None)
                self.pullback.pop(-side,None)
                self.pullback_pivots.pop(-side,None)
                self.legs.clear()
            return Event("BOS",side,target,t,promoted)

        if pre.phase==0 and pre.direction==0:
            if len(pre.boot)==2:
                for side in (1,-1):
                    if breaks(pre.boot[side],side):
                        self.direction=side
                        self.confirmed=False
                        self.priming=pre.boot[-side]
                        self.protected.clear()
                        self.weak.clear()
                        self.clear_geometry()
                        self.boot.clear()
                        return Event("Bootstrap Resolve",side,pre.boot[side],t)
            return None
        if pre.phase==0 and not pre.confirmed and breaks(pre.priming,-pre.direction):
            event=Event("Priming Reset",-pre.direction,pre.priming,t)
            self.reset()
            return event
        if pre.phase:
            if breaks(pre.reclaim,-pre.phase):
                event=Event("Failed CHoCH",pre.phase,pre.reclaim,t,transition_anchor_ms=pre.transition_start)
                self.reset()
                return event
            return bos(pre.phase)
        side=pre.direction
        protection=self.protected.get(-side)
        if pre.confirmed and protection is not None and protection.provenance=="bos_strong" and breaks(protection,-side):
            source=pre.weak.get(side)
            leg=pre.legs.get(side)
            if leg is not None and leg.wick is not None and (source is None or more(leg.wick.units,source.wick.units,side)):
                source=Pivot(side,leg.close if leg.close is not None else leg.wick.units,leg.wick,t)
            if source is None:
                source=pre.last.get(side)
            self.phase=-side
            self.transition_start=t
            self.reclaim=source
            self.protected.clear()
            self.weak.clear()
            self.clear_geometry()
            return Event("CHoCH",-side,protection,t,transition_anchor_ms=t)
        return bos(side)


class Reference15:
    """Fixed-anchor, complete-slot candidate port; stops on gaps, no invented repairs."""
    def __init__(self,settings, *, start_ms=START):
        if type(start_ms) is not int or start_ms < 0 or start_ms % H4:
            raise ValueError("initialization must align to a UTC 4h boundary")
        self.settings=settings
        self.noise=Noise()
        self.atr15=ATR()
        self.atr4=ATR()
        self.vol4=None
        self.evidence=Evidence()
        self.dc=DirectionalChange()
        self.internal=Internal()
        self.next_open=start_ms
        self.block=[]

    def step(self,bar:CompletedCandle):
        if bar.timeframe!="15m" or bar.open_ms!=self.next_open or not bar.complete:
            raise ValueError("reference candidate requires contiguous complete 15m input from fixed anchor")
        s=self.settings
        h,l,c=bar.high_units/100,bar.low_units/100,bar.close_units/100
        noise_before=self.noise.value
        atr_before=self.atr15.value
        vol_before=self.vol4
        ready=self.noise.ready(s) and noise_before is not None and self.noise.prev is not None
        p=event=scale=None
        if ready:
            sc=max(s.tick,noise_before)
            macro=max(4*sc,vol_before) if vol_before is not None else 4*sc
            scale=max(atr_before if atr_before is not None else 3*sc,.20*macro)
            self.evidence.update(c-self.noise.prev,sc,s)
            pre=deepcopy(self.internal)
            distance=max(s.tick,s.swing_k*max(s.tick,scale))
            p=self.dc.update(bar,distance)
            self.internal.on_pivot(p)
            event=self.internal.detect(pre,bar,max(s.tick,s.break_k*max(s.tick,scale)))
            if event is not None and event.kind in ("Failed CHoCH","Bootstrap Resolve","Priming Reset"):
                self.dc.reset(bar,distance)
                self.evidence=Evidence()
            self.internal.geometry(bar)
        self.noise.update(c,s)
        self.atr15.update(h,l,c,s.atr15_length)
        # Pine's 4H accumulator receives only post-noise-warmup 15M bars.
        if ready:
            if self.block and self.block[0].open_ms//H4!=bar.open_ms//H4:
                self.block=[]
            self.block.append(bar)
            if bar.available_at_ms%H4==0:
                if len(self.block)==16:
                    self.atr4.update(max(b.high_units for b in self.block)/100,
                                     min(b.low_units for b in self.block)/100,c,s.atr4_length)
                    raw=self.atr4.value
                    if raw is not None:
                        if self.vol4 is None:
                            self.vol4=raw
                        else:
                            alpha=2/(s.atr4_length+1)
                            bounded=max(self.vol4/1.5,min(self.vol4*1.5,raw))
                            self.vol4=alpha*bounded+(1-alpha)*self.vol4
                self.block=[]
        self.next_open=bar.available_at_ms
        return {"at_ms":bar.available_at_ms,"ready":ready,"noise_before":noise_before,
                "atr15_before":atr_before,"vol4_before":vol_before,"structure_scale":scale,
                "pivot":p,"event":event,"direction":self.internal.direction,"phase":self.internal.phase,
                "confirmed":self.internal.confirmed,"weak":dict(self.internal.weak),
                "protected":dict(self.internal.protected),"evidence":deepcopy(self.evidence)}
