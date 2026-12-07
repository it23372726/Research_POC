import unittest
from test_smc_relative_pullback import bar
from research_poc.smc.swing_audit import evaluate


class SwingAuditTests(unittest.TestCase):
    def test_lock_case_and_intervals(self):
        bs = [bar(i,h,l) for i,(h,l) in enumerate([(100,80),(200,80),(140,120),(135,115),
                  (150,125),(145,121),(130,110),(142,120)])]
        r = evaluate(bs, "15m")
        self.assertTrue(r["invariants_pass"])
        self.assertEqual(r["methods"]["pullback"]["events"],0)
        w=r["methods"]["previous_wick"]
        self.assertEqual(w["events"],4)
        self.assertEqual(sum(w["inter_confirmation_slots_histogram"].values()),3)
        self.assertEqual(w["longest_silent_intervals"][0]["kind"],"startup")

    def test_gap_is_not_counted_as_silence(self):
        bs=[bar(0,100,80),bar(1,120,95),bar(2,110,90),bar(100,120,100),bar(101,110,95)]
        r=evaluate(bs,"15m")
        for m in r["methods"].values():
            self.assertTrue(all(x["slots"]<=3 for x in m["longest_silent_intervals"]))

    def test_duplicate_rejected(self):
        with self.assertRaises(ValueError):evaluate([bar(0,100,80),bar(0,100,80)],"15m")
