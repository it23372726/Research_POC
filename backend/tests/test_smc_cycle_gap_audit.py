import unittest
from research_poc.smc.cycle_gap_audit import CycleGap, audit
from test_smc_nested_cycles import bars, swing, VALUES


class CycleGapAuditTests(unittest.TestCase):
    def test_distinguish_waiting_and_available_boundaries(self):
        bs = bars(VALUES)
        from research_poc.smc.nested_cycles import Cycle
        d = Cycle("4h", "previous_wick", "external")
        gap = None
        for i, b in enumerate(bs[:10]):
            observations = (swing(bs,1,"high",2),) if i==2 else (swing(bs,4,"high",5),) if i==5 else ()
            d.advance(b, bs[:i+1], observations, 1)
            if i == 3:
                gap = CycleGap(d.snapshot())
            elif i > 3:
                gap.observe(b, d.snapshot(), (), ())
        row = gap.summary("cutoff", bs[9].available_at_ms)
        self.assertEqual(row["awaiting_weak"], 1)
        self.assertEqual(row["waiting_on_boundaries"], 5)
        self.assertEqual(row["weak_units"], 160)
        self.assertEqual(row["strong_units"], 100)
        self.assertEqual(row["age_hours"], 24)

    def test_no_data(self):
        result = audit([], "4h")
        self.assertEqual(result["external"]["longest_cycles"], [])
        self.assertEqual(result["internal"]["longest_cycles"], [])
