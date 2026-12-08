"""Audit v2 reference lifecycle and every direction change."""
import argparse
from collections import Counter
from dataclasses import asdict
import json
from research_poc.engine.contracts import WIDTHS
from research_poc.smc.internal import bars_until
from research_poc.smc.internal_responsive import studies


def evaluate(bars, engines):
    previous = {m:e.machine.snapshot() for m,e in engines.items()}
    counts = {m:Counter() for m in engines}
    diagnostics = {m:Counter() for m in engines}
    ledger = {m:set() for m in engines}
    gaps = {m:0 for m in engines}
    last_event = {m:None for m in engines}
    last = None
    rows = 0
    for b in bars:
        rows += 1
        valid = b.complete and b.trade_count>0 and (last is None or b.open_ms==last+WIDTHS[b.timeframe])
        last = b.open_ms
        for method,engine in engines.items():
            before = previous[method]
            swings,events,after = engine.update(b)
            previous[method] = after
            diagnostics[method].update(after['diagnostics'])
            refs = dict(before['targets']) if valid else {}
            bias = before['direction'] if valid else None
            if not valid:
                last_event[method] = None
            crossed = [p for p in refs.values() if (b.close_units>p['price_units'] if p['side']=='high' else b.close_units<p['price_units'])]
            if len(crossed)>1 or len(events)!=len(crossed):
                raise ValueError('invalid number of breaks')
            for p,e in zip(crossed,events):
                direction = 'bullish' if p['side']=='high' else 'bearish'
                kind = 'initial_break' if bias is None else 'BOS' if bias==direction else 'CHoCH'
                if (asdict(e.level)!=p or e.kind!=kind or e.direction!=direction or e.protection is not None
                        or e.confirmed_at_ms!=b.available_at_ms or e.trigger_open_ms!=b.open_ms
                        or e.close_units!=b.close_units or p['qualified_at_ms']>=b.available_at_ms):
                    raise ValueError('invalid event evidence')
                del refs[p['side']]
                bias=direction
                counts[method][kind]+=1
                k=(e.confirmed_at_ms,e.kind,e.direction,e.level.price_units,e.level.source_minute_ms)
                if k in ledger[method]: raise ValueError('duplicate event')
                ledger[method].add(k)
                if last_event[method] is not None:
                    gaps[method]=max(gaps[method],e.confirmed_at_ms-last_event[method])
                last_event[method]=e.confirmed_at_ms
            for s in swings:
                refs.pop(s.side,None)
                if not (b.close_units>s.price_units if s.side=='high' else b.close_units<s.price_units):
                    refs[s.side]={'side':s.side,'price_units':s.price_units,'origin_ms':s.origin_ms,
                                  'source_minute_ms':s.source_minute_ms,'qualified_at_ms':b.available_at_ms,
                                  'swing_available_at_ms':s.available_at_ms,'established_by':None}
            if after['targets']!=refs or after['direction']!=bias or after['strong'] is not None or after['weak'] is not None:
                raise ValueError('incorrect reference lifecycle or hidden direction change')
    comparison=None
    if len(engines)==2:
        a,c=(ledger[m] for m in ('previous_wick','minute_pw'))
        comparison={'shared':len(a&c),'pw_only':len(a-c),'minute_only':len(c-a)}
    return {'rows':rows,'methods':{m:{'events':dict(counts[m]),'diagnostics':dict(diagnostics[m]),
            'max_inter_break_hours':gaps[m]/3600000} for m in engines},'comparison':comparison,'invariants_pass':True}


def main():
    from research_poc.storage.configured import InspectionHistory
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--timeframe',choices=('15m','4h','both'),default='both')
    p.add_argument('--minute-informed',action='store_true')
    a=p.parse_args();view=InspectionHistory();end=view.store.cutoff
    reports={tf:evaluate(bars_until(view,tf,end),studies(view,tf,end,a.minute_informed))
             for tf in (tuple(WIDTHS) if a.timeframe=='both' else (a.timeframe,))}
    print(json.dumps({'canonical_fingerprint':view.store.canonical_key,'derived_fingerprint':view.store.derived_key,
                      'status':view.status,'timeframes':reports,'research_accepted':False},indent=2))

if __name__=='__main__':
    main()
