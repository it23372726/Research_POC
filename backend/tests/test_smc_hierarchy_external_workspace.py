import unittest
from types import SimpleNamespace
from research_poc.engine.contracts import WIDTHS
from research_poc.smc.hierarchy_external import HierarchyExternal
from research_poc.smc.hierarchy_workspace import HierarchySeries, HierarchyIndex
from test_smc_hierarchy_external import fixture


def index(prefix=None):
    series = {}
    for tf in WIDTHS:
        bars, batches = fixture(tf)
        machine = HierarchyExternal(tf, "previous_wick", 2)
        out = HierarchySeries(tf, 2)
        last = None
        for i, bar in enumerate(bars):
            if prefix is not None and bar.available_at_ms > prefix:
                break
            selected = batches.get(i, ())
            if selected:
                last = selected[-1]
            events = machine.update(bar, selected)
            out.append_hierarchy(bar, (), selected,
                {"last_selected": last, "pending": 0, "diagnostics": ()},
                machine.snapshot(), events)
        out.finish()
        series[tf] = out
    view = SimpleNamespace(store=SimpleNamespace(canonical_key="c", derived_key="d", cutoff=15*WIDTHS["4h"]),
                           quality_fingerprint="q")
    return HierarchyIndex(view, "hierarchy-external-pw-it", series)


class HierarchyExternalWorkspaceTests(unittest.TestCase):
    def test_prefix_and_protection_projection(self):
        run = index()
        for t in (WIDTHS["15m"], 9*WIDTHS["15m"],10*WIDTHS["15m"], 13*WIDTHS["4h"]):
            r = run.project(0,run.end,t)
            self.assertEqual(r,index(t).project(0,run.end,t))
            self.assertFalse(r["selection_only"])
            self.assertFalse(r["research_accepted"])
            self.assertTrue(all(e["confirmed_at_ms"]<=t for e in r["events"]))
            self.assertTrue(all(l["qualified_at_ms"]<=t for l in r["snapshot"]["levels"]))
        t=10*WIDTHS["15m"]
        r=run.project(0,run.end,t)
        self.assertEqual([e["kind"] for e in r["events"]],["initial_break","BOS"])
        self.assertEqual(r["events"][-1]["level_price_units"],"140")
        self.assertEqual(r["events"][-1]["promoted"]["price_units"],"125")
