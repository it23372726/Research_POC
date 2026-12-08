import unittest
from research_poc.engine.contracts import CompletedCandle
from research_poc.smc.minute_pw import MinutePW, MinuteCursor, evaluate
from research_poc.smc.relative_pullback import RelativePullbackStudy
from test_smc_swing_review import bar, minute


def outside(i, upper, lower):
    t = i*900000
    rows = [minute(t+j*60000, 130 if j==upper else 110, 70 if j==lower else 95) for j in range(15)]
    return CompletedCandle("15m",t,t+900000,100,130,70,100,t+upper*60000,t+lower*60000,15,True), rows


def setup():
    d=MinutePW("15m")
    d.update(bar(0,100,80))
    d.update(bar(1,120,95))
    return d


class MinuteTests(unittest.TestCase):
    def test_extension_first(self):
        d=setup(); b,rows=outside(2,2,8)
        e,=d.update(b,lambda *_:rows)
        self.assertEqual((e.side,e.price_units,e.origin_ms,e.available_at_ms),("high",130,b.open_ms,b.available_at_ms))
        self.assertEqual(d.snapshot()["side"],"low")
        f,=d.update(bar(3,131,90))
        self.assertEqual((f.price_units,f.origin_ms),(70,b.open_ms))
        self.assertLess(e.source_minute_ms,f.source_minute_ms)

    def test_reversal_first(self):
        d=setup(); b,rows=outside(2,8,2)
        a,c=d.update(b,lambda *_:rows)
        self.assertEqual([(e.side,e.price_units) for e in (a,c)],[("high",120),("low",70)])
        self.assertEqual(a.available_at_ms,c.available_at_ms)
        self.assertEqual(d.snapshot()["side"],"high")
        e,=d.update(bar(3,110,60))
        self.assertEqual(e.price_units,130)
        self.assertLess(c.source_minute_ms,e.source_minute_ms)

    def test_same_minute_falls_back(self):
        d=setup(); b,rows=outside(2,2,2)
        self.assertEqual(d.update(b,lambda *_:rows),())
        self.assertEqual(d.last_resolution,"same_minute")
        self.assertEqual(d.snapshot()["price_units"],130)

    def test_interleaved_falls_back(self):
        d=setup(); b,rows=outside(2,2,8)
        rows[10]["high_price_units"]=125
        self.assertEqual(d.update(b,lambda *_:rows),())
        self.assertEqual(d.last_resolution,"interleaved")

    def test_missing_minute_falls_back(self):
        d=setup(); b,rows=outside(2,2,8)
        self.assertEqual(d.update(b,lambda *_:rows[1:]),())
        self.assertEqual(d.last_resolution,"incomplete_minutes")

    def test_no_evidence_falls_back(self):
        d=setup(); b,_=outside(2,2,8)
        self.assertEqual(d.update(b),())
        self.assertEqual(d.last_resolution,"no_minute_evidence")

    def test_ordinary_geometry_matches_pw(self):
        a=RelativePullbackStudy("15m"); b=MinutePW("15m")
        for c in [bar(0,100,80),bar(1,120,95),bar(2,110,90),bar(3,125,100)]:
            self.assertEqual([(e.side,e.price_units,e.available_at_ms) for e in a.update(c)],
                             [(e.side,e.price_units,e.available_at_ms) for e in b.update(c)])

    def test_cursor_and_evaluate(self):
        b,rows=outside(2,2,8)
        cursor=MinuteCursor(rows)
        report=evaluate([bar(0,100,80),bar(1,120,95),b,bar(3,131,90)],"15m",cursor.read)
        self.assertTrue(report["invariants_pass"])
        self.assertEqual(report["resolution_counts"]["upper_then_lower"],1)
        with self.assertRaises(ValueError):cursor.read(b.open_ms,b.available_at_ms)

    def test_gap_does_not_read_minutes(self):
        d=setup();b,_=outside(3,2,8)
        self.assertEqual(d.update(b,lambda *_:self.fail("read across gap")),())

    def test_prefix(self):
        b,rows=outside(2,8,2)
        bars=[bar(0,100,80),bar(1,120,95),b,bar(3,110,60),bar(4,111,80)]
        def run(n):
            d=MinutePW("15m")
            return [e for x in bars[:n] for e in d.update(x,lambda *_:rows)]
        all_events=run(len(bars))
        for n in range(1,len(bars)+1):
            self.assertEqual(run(n),[e for e in all_events if e.available_at_ms<=bars[n-1].available_at_ms])

    def test_mirrored_order_and_prices(self):
        from dataclasses import replace
        b,rows=outside(2,8,2)
        bars=[bar(0,100,80),bar(1,120,95),b,bar(3,110,60)]
        def mirror(x):
            return replace(x,open_units=300-x.open_units,close_units=300-x.close_units,
                           high_units=300-x.low_units,low_units=300-x.high_units,
                           high_source_ms=x.low_source_ms,low_source_ms=x.high_source_ms)
        mirrored=[dict(r,open_price_units=300-r['open_price_units'],close_price_units=300-r['close_price_units'],
                       high_price_units=300-r['low_price_units'],low_price_units=300-r['high_price_units']) for r in rows]
        a=MinutePW('15m'); m=MinutePW('15m')
        for x in bars:
            es=a.update(x,lambda *_:rows)
            ms=m.update(mirror(x),lambda *_:mirrored)
            self.assertEqual([(e.side,e.price_units,e.source_minute_ms,e.available_at_ms) for e in es],
                             [('low' if e.side=='high' else 'high',300-e.price_units,e.source_minute_ms,e.available_at_ms) for e in ms])

    def test_four_hour_boundary(self):
        w=14400000
        def candle(i,h,l):
            return CompletedCandle('4h',i*w,(i+1)*w,100,h,l,100,i*w,i*w,1,True)
        d=MinutePW('4h')
        d.update(candle(0,105,80)); d.update(candle(1,120,95))
        t=2*w
        rows=[minute(t+j*60000,130 if j==30 else 110,70 if j==200 else 95) for j in range(240)]
        b=CompletedCandle('4h',t,t+w,100,130,70,100,t+30*60000,t+200*60000,240,True)
        e,=d.update(b,lambda *_:rows)
        self.assertEqual(e.available_at_ms,t+w)
        self.assertEqual(e.crossing_minute_ms,t+200*60000)
