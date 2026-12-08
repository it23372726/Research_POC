import unittest
from types import SimpleNamespace
from research_poc.engine.contracts import WIDTHS
from research_poc.smc.hierarchy import Hierarchy
from research_poc.smc.hierarchy_workspace import HierarchyIndex, HierarchySeries
from test_smc_hierarchy import fixture


def index(prefix=None):
    series = {}
    for tf in WIDTHS:
        bars, batches = fixture([110,150,120,160,130,155,120], [90,95,100,105,110,115,120], tf=tf)
        machine = Hierarchy(tf, "previous_wick", 2)
        out = HierarchySeries(tf, 2)
        for i, bar in enumerate(bars):
            if prefix is not None and bar.available_at_ms > prefix:
                break
            ranked, selected = machine.update(bar, batches.get(i, ()))
            out.append_hierarchy(bar, ranked, selected, machine.snapshot())
        out.finish()
        series[tf] = out
    view = SimpleNamespace(store=SimpleNamespace(canonical_key="c", derived_key="d", cutoff=15*WIDTHS["4h"]),
                           quality_fingerprint="q")
    return HierarchyIndex(view, "hierarchy-pw-it", series)


class HierarchyWorkspaceTests(unittest.TestCase):
    def test_prefix_projection_and_exact_roles(self):
        full = index()
        for cutoff in (WIDTHS["15m"],5*WIDTHS["15m"],6*WIDTHS["15m"],10*WIDTHS["15m"],15*WIDTHS["15m"],15*WIDTHS["4h"]):
            a = full.project(0,full.end,cutoff)
            b = index(prefix=cutoff).project(0,full.end,cutoff)
            self.assertEqual(a,b)
            self.assertTrue(a["selection_only"])
            self.assertFalse(a["research_accepted"])
            self.assertEqual(a["events"],[])
            self.assertEqual(a["snapshot"]["levels"],[])
            for s in a["external_swings"]:
                self.assertLessEqual(s["evidence_at_ms"],s["available_at_ms"])
                self.assertLessEqual(s["available_at_ms"],cutoff)
                self.assertEqual(s["hierarchy_rank"],1 if s["bridge"] else 2)
                self.assertEqual(s["hierarchy_segment"],1)

    def test_ranked_and_selected_are_distinct(self):
        run=index()
        r=run.project(0,run.end,run.end)
        swings=[s for s in r["external_swings"] if s["timeframe"]=="4h"]
        self.assertEqual(sum(s["hierarchy_role"]=="ranked" for s in swings),3)
        self.assertEqual(sum(s["hierarchy_role"]=="selected" for s in swings),5)
        self.assertEqual(sum(s["bridge"] for s in swings),2)
        self.assertEqual(run.series["4h"].summary()["bridges"],2)

    def test_source_minute_window_and_unavailable_marker(self):
        run=index();w=WIDTHS["4h"];start=2*w+60000
        before=run.project(start,start+60000,5*w-1)
        self.assertFalse(before["external_swings"])
        after=run.project(start,start+60000,15*w)
        self.assertEqual({s["hierarchy_role"] for s in after["external_swings"]},{"ranked","selected"})
        self.assertTrue(all(s["source_minute_ms"]==start for s in after["external_swings"]))
