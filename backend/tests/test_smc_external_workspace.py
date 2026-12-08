import unittest
from types import SimpleNamespace
from research_poc.smc.external_workspace import ExternalIndex, SeriesIndex
from research_poc.smc.external import ExternalStructure
from research_poc.engine.contracts import WIDTHS
from test_smc_external import fixture


def index(method="previous_wick", prefix=None):
    series = {}
    for tf, width in WIDTHS.items():
        bs, batches = fixture(tf, method)
        machine = ExternalStructure(tf, method)
        out = SeriesIndex(tf)
        for i, b in enumerate(bs):
            if prefix is not None and b.available_at_ms > prefix:
                break
            ss = batches.get(i, ())
            for s in ss:
                s.classification = "H" if s.side == "high" else "L"
            es = machine.update(b, ss)
            out.append(b, ss, es, machine.snapshot())
        series[tf] = out
    view = SimpleNamespace(store=SimpleNamespace(canonical_key="c", derived_key="d", cutoff=15*WIDTHS["4h"]),
                           quality_fingerprint="q")
    return ExternalIndex(view, "external-pw" if method == "previous_wick" else "external-minute-pw", series)


class ExternalWorkspaceTests(unittest.TestCase):
    def test_rewind_and_prefix_invariance(self):
        full = index()
        for cutoff in (0, 1, 3*WIDTHS["15m"], 4*WIDTHS["15m"], 11*WIDTHS["15m"],
                       4*WIDTHS["4h"], 11*WIDTHS["4h"]):
            a = full.project(0, full.end, cutoff)
            b = index(prefix=cutoff).project(0, full.end, cutoff) if cutoff >= WIDTHS["15m"] else None
            if b is not None:
                self.assertEqual(a, b)
            self.assertTrue(all(e["confirmed_at_ms"] <= cutoff for e in a["events"]))
            self.assertTrue(all(s["available_at_ms"] <= cutoff for s in a["external_swings"]))
            if a["snapshot"]:
                self.assertLessEqual(a["snapshot"]["at_ms"], cutoff)
                self.assertTrue(all(l["qualified_at_ms"] <= cutoff for l in a["snapshot"]["levels"]))

    def test_actual_level_state_and_exact_quantities(self):
        run = index(); w = WIDTHS["15m"]
        r = run.project(0, 8*w, 8*w)
        self.assertEqual(r["snapshot"]["decision_state"], "bullish · confirmed")
        self.assertEqual(r["snapshot"]["context_state"], "unresolved")
        self.assertEqual({l["role"]:l["price_units"] for l in r["snapshot"]["levels"]},
                         {"Strong Low":"100", "Weak High":"150"})
        e, = r["events"]
        self.assertEqual((e["kind"],e["level_price_units"],e["promoted"]["price_units"]),
                         ("initial_break","120","100"))
        self.assertFalse(r["research_accepted"])

    def test_window_intersecting_parent_trigger(self):
        run = index(); w = WIDTHS["4h"]
        r = run.project(3*w+60000, 4*w, 4*w)
        self.assertEqual([(e["timeframe"], e["kind"]) for e in r["events"]], [("4h","initial_break")])
        self.assertEqual(run.project(3*w+60000,4*w,4*w-1)["events"], [])

    def test_raw_wick_visible_in_lower_timeframe_window(self):
        run=index(); w=WIDTHS["4h"]
        start=w+60000
        swings=run.project(start,start+60000,3*w)["external_swings"]
        self.assertEqual([(s["timeframe"],s["source_minute_ms"]) for s in swings],[("4h",start)])
        self.assertEqual(run.project(start,start+60000,3*w-1)["external_swings"],[])

    def test_both_methods_distinct_identity(self):
        a,b=index(),index("minute_pw")
        self.assertNotEqual(a.fingerprint,b.fingerprint)
        self.assertEqual(b.project(0,b.end,b.end)["engine_id"],"external-minute-pw")

    def test_outside_coverage_empty(self):
        run=index();r=run.project(0,run.end,run.end+1)
        self.assertFalse(r["in_range"])
        self.assertEqual(r["events"],[])
        self.assertEqual(r["external_swings"],[])
        self.assertIsNone(r["snapshot"])
