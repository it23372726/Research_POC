import unittest
from research_poc.engine.contracts import CompletedCandle, WIDTHS
from research_poc.smc.swing_review import Probe, compare, first_crossings, review_minutes
from research_poc.smc.relative_pullback import RelativePullbackStudy


def bar(i, h, l, close=None):
    w = WIDTHS["15m"]
    c = (h+l)//2 if close is None else close
    return CompletedCandle("15m", i*w, (i+1)*w, c,h,l,c,i*w,i*w,1,True)


def minute(t, h=110, l=90, trades=1):
    return dict(open_time_ms=t, available_at_ms=t+60000, open_price_units=100,
                high_price_units=h,low_price_units=l,close_price_units=100,trade_count=trades)


def fixture(upper_slot, lower_slot, side="high"):
    rows = [minute(i*60000, 130 if i==upper_slot else 110, 70 if i==lower_slot else 90) for i in range(15)]
    b = CompletedCandle("15m",0,900000,100,130,70,100,upper_slot*60000,lower_slot*60000,15,True)
    return Probe(b,side,120,80),rows


class ReviewTests(unittest.TestCase):
    def test_first_crossings_and_mirror(self):
        for u,l,order in ((2,4,"upper_first"),(4,2,"lower_first"),(2,2,"same_minute")):
            p, rows = fixture(u,l)
            self.assertEqual(first_crossings(p,rows)["order"],order)

    def test_first_cross_not_final_extreme(self):
        p, rows = fixture(8,3)
        rows[1]["high_price_units"] = 125
        self.assertEqual(first_crossings(p,rows)["upper_cross_ms"],60000)
        self.assertEqual(first_crossings(p,rows)["order"],"upper_first")

    def test_missing_and_mismatch(self):
        p, rows = fixture(2,4)
        self.assertEqual(first_crossings(p,rows[1:])["order"],"incomplete_minutes")
        rows[2]["trade_count"] = 0
        self.assertEqual(first_crossings(p,rows)["order"],"source_mismatch")

    def test_overlap_and_no_future(self):
        p, rows = fixture(2,4)
        b = CompletedCandle("4h",0,14400000,100,130,70,100,120000,240000,240,True)
        result = review_minutes([p,Probe(b,"low",120,80)], rows+[minute(i*60000) for i in range(15,240)])
        self.assertEqual(result["15m"]["counts"],{"extension_first":1})
        self.assertEqual(result["4h"]["counts"],{"reversal_first":1})

    def test_missing_tail(self):
        p, rows=fixture(2,4)
        self.assertEqual(review_minutes([p],rows[:8])["15m"]["counts"],{"incomplete_minutes":1})

    def test_startup_probe(self):
        r,probes=compare([bar(0,110,90),bar(1,130,70)],"15m")
        self.assertEqual(r["startup_deferrals"],1)
        self.assertEqual((probes[0].upper,probes[0].lower),(110,90))

    def test_plateau_and_inside(self):
        d=RelativePullbackStudy("15m")
        bars=[bar(0,100,80),bar(1,120,90),bar(2,120,95),bar(3,115,98),bar(4,114,97)]
        es=[e for b in bars for e in d.update(b)]
        self.assertEqual(len(es),1)
        self.assertEqual((es[0].origin_ms,es[0].price_units),(bars[1].open_ms,120))

    def test_outside_active_thresholds(self):
        r,probes=compare([bar(0,100,80),bar(1,120,90),bar(2,115,95),bar(3,125,94)],"15m")
        self.assertEqual(r["outside_deferrals"],1)
        self.assertEqual((probes[0].side,probes[0].upper,probes[0].lower),("high",120,95))

    def test_comparison_counts(self):
        bars=[bar(i,h,l,c) for i,(h,l,c) in enumerate([(100,80,90),(120,95,110),(115,90,100),(125,100,120),(118,97,98),(130,110,125)])]
        r,_=compare(bars,"15m")
        self.assertEqual(r["pw"],r["exact_shared"]+r["pw_only"])
        self.assertEqual(r["pc"],r["exact_shared"]+r["pc_only"])
        self.assertEqual(sum(r["shared_availability"].values()),r["exact_shared"])

    def test_unordered_minutes_rejected(self):
        p,rows=fixture(2,4)
        with self.assertRaises(ValueError): review_minutes([p],[rows[0],rows[0]])

    def test_pc_is_not_always_subset(self):
        candles=[(128,111,126),(111,95,110),(115,109,111),(125,76,116),(127,126,126)]
        r,_=compare([bar(i,*v) for i,v in enumerate(candles)],"15m")
        self.assertFalse(r["pc_subset_of_pw"])
        self.assertEqual(r["pc_only_examples"][0]["price_units"],76)
        self.assertEqual(r["pw_only_examples"][0]["price_units"],95)

    def test_flat_start_reference(self):
        r,probes=compare([bar(0,100,100),bar(1,130,70)],"15m")
        self.assertEqual(r["startup_deferrals"],1)
        self.assertEqual((probes[0].upper,probes[0].lower),(100,100))
