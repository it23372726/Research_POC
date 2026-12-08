"""Compare both internal structure inputs and independently audit every break."""
import argparse
from collections import Counter
from dataclasses import asdict
import json

from research_poc.engine.contracts import WIDTHS
from research_poc.smc.internal import bars_until, studies


def crosses(close, level):
    return close > level['price_units'] if level['side'] == 'high' else close < level['price_units']


def evaluate(bars, engines):
    counts = {m: Counter() for m in engines}
    phases = {m: Counter() for m in engines}
    diagnostics = {m: Counter() for m in engines}
    ledgers = {m: {} for m in engines}
    previous = {m: e.machine.snapshot() for m,e in engines.items()}
    seen = {}
    last = None
    for b in bars:
        if last is not None and b.open_ms <= last:
            raise ValueError('nonascending audit input')
        valid = b.complete and b.trade_count > 0 and (last is None or b.open_ms == last + WIDTHS[b.timeframe])
        last = b.open_ms
        seen[b.open_ms] = b
        for method, engine in engines.items():
            before = previous[method]
            _, events, after = engine.update(b)
            previous[method] = after
            phases[method][after['phase']] += 1
            diagnostics[method].update(after['diagnostics'])
            expected = None
            if valid:
                if before['strong'] and crosses(b.close_units,before['strong']):
                    expected = ('CHoCH',before['strong'])
                else:
                    for side,level in before['targets'].items():
                        if before['pullbacks'][side] and crosses(b.close_units,level):
                            expected = ('BOS' if before['direction'] == ('bullish' if side=='high' else 'bearish') else 'initial_break',level)
            if len(events) != int(expected is not None):
                raise ValueError('missed or invented eligible break')
            if not events:
                if valid and before['strong'] != after['strong']:
                    raise ValueError('protection changed without break')
                continue
            event, = events
            kind,level = expected
            if (event.kind != kind or asdict(event.level) != level or event.confirmed_at_ms != b.available_at_ms
                    or event.close_units != b.close_units or event.trigger_open_ms != b.open_ms
                    or event.level.qualified_at_ms >= b.available_at_ms):
                raise ValueError('invalid break evidence')
            if kind == 'CHoCH':
                if event.protection is not None or after['strong'] is not None or after['phase'] != 'transition':
                    raise ValueError('invented reversal protection')
            else:
                p = event.protection
                side = 'low' if event.direction == 'bullish' else 'high'
                width = WIDTHS[b.timeframe]
                candidates = []
                for t in range(event.level.origin_ms,b.open_ms+width,width):
                    candle = seen[t]
                    source = getattr(candle,side+'_source_ms')
                    price = getattr(candle,side+'_units')
                    if source > event.level.source_minute_ms and (price < event.level.price_units if side=='low' else price > event.level.price_units):
                        candidates.append((price,source,t))
                exact = min(candidates,key=lambda v:(v[0] if side=='low' else -v[0],v[1]))
                if (p is None or p.side != side or (p.price_units,p.source_minute_ms,p.origin_ms) != exact
                        or p.established_by != event.event_id or p.qualified_at_ms != b.available_at_ms
                        or after['strong'] != asdict(p)):
                    raise ValueError('incorrect pullback protection')
            counts[method][event.kind] += 1
            key=(event.confirmed_at_ms,event.kind,event.direction,event.level.price_units,event.level.source_minute_ms)
            ledgers[method][key] = event
    result = {m: {'events':dict(counts[m]),'phase_rows':dict(phases[m]),'diagnostics':dict(diagnostics[m])} for m in engines}
    comparison = None
    if len(engines)==2:
        a,b = (ledgers[m] for m in ('previous_wick','minute_pw'))
        shared = a.keys() & b.keys()
        comparison={'exact_shared_breaks':len(shared),'pw_only':len(a)-len(shared),'minute_only':len(b)-len(shared),
                    'shared_identical_protection':sum(a[k].protection==b[k].protection if a[k].protection is None else
                       b[k].protection is not None and (a[k].protection.price_units,a[k].protection.source_minute_ms)==(b[k].protection.price_units,b[k].protection.source_minute_ms) for k in shared)}
    return {'rows':len(seen),'methods':result,'comparison':comparison,'invariants_pass':True}


def main():
    from research_poc.storage.configured import InspectionHistory
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--timeframe',choices=('15m','4h','both'),default='both')
    p.add_argument('--minute-informed',action='store_true')
    args=p.parse_args(); view=InspectionHistory(); end=view.store.cutoff
    reports={tf:evaluate(bars_until(view,tf,end),studies(view,tf,end,args.minute_informed)) for tf in (tuple(WIDTHS) if args.timeframe=='both' else (args.timeframe,))}
    print(json.dumps({'canonical_fingerprint':view.store.canonical_key,'derived_fingerprint':view.store.derived_key,'status':view.status,'timeframes':reports,'research_accepted':False},indent=2))


if __name__=='__main__':
    main()
