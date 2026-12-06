import argparse
from pathlib import Path
import sys
import unittest
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"src"))
from research_poc.engine.parity_workspace import (
    parameters,from_args,run_projection,comparison_cases,event_line_origin,PINE_ID,FULL_ID,PINE_CONFIG,CONFIG)
from research_poc.engine.reference15 import Settings,START
from research_poc.engine.primary4 import PrimarySettings
from research_poc.engine.contracts import H4,M15

class ParityWorkspaceTests(unittest.TestCase):
    def test_original_defaults_and_explicit_tick(self):
        parser=argparse.ArgumentParser()
        parameters(parser)
        args=parser.parse_args(["--tick-units","10"])
        self.assertEqual(from_args(args),(Settings(10),PrimarySettings()))
        self.assertEqual(args.profile,"pine_reference")
        self.assertNotEqual(PINE_CONFIG,CONFIG)
        args=parser.parse_args(["--tick-units","1","--mode","choch_only","--swing-k","1.5"])
        settings,primary=from_args(args)
        self.assertEqual(settings.tick_units,1)
        self.assertEqual(settings.swing_k,1.5)
        self.assertFalse(primary.hybrid)

    def test_fixed_selector_isolation_and_metadata(self):
        ident=dict(profile="pine_reference",start_ms=START,settings={"tick_units":10},
                   primary_settings={"hybrid":True},source_sha256="source")
        artifact=("directory",{"identity":ident})
        with patch("research_poc.engine.parity_workspace.load",return_value=artifact) as load, \
             patch("research_poc.engine.parity_workspace.project",return_value={"available":True}) as project:
            result=run_projection("view",PINE_ID,START,START+H4,START+M15)
            load.assert_called_once_with("view",PINE_CONFIG)
            project.assert_called_once_with(artifact,START,START+H4,START+M15)
            self.assertEqual(result["engine_id"],PINE_ID)
            self.assertEqual(result["settings"],{"tick_units":10})
        with patch("research_poc.engine.parity_workspace.load",return_value=None) as load:
            self.assertFalse(run_projection("view",FULL_ID,0,H4,H4)["available"])
            load.assert_called_once_with("view",CONFIG)
        ident["profile"]="research_full_candidate"
        with patch("research_poc.engine.parity_workspace.load",return_value=artifact):
            with self.assertRaises(ValueError):
                run_projection("view",PINE_ID,START,START+H4,START+M15)

    def test_first_comparison_cases_and_line_anchor(self):
        t=START+2*H4
        e=dict(timeframe="4h",kind="BOS",direction="above",origin_ms=START+M15,
               qualified_at_ms=START+H4,confirmed_at_ms=t,trigger_open_ms=t-H4,
               level_price_units="1234567",event_id="e")
        self.assertEqual(event_line_origin(e),START)
        cases=comparison_cases({"events":[e,{**e,"confirmed_at_ms":t+H4}]})
        self.assertEqual(len(cases),1)
        self.assertEqual(cases[0]["price_usdt"],"12345.67")
        self.assertEqual(cases[0]["cutoff_at_ms"],t)
        self.assertEqual(cases[0]["line_start_utc"],"2024-05-01 00:00:00 UTC")
        self.assertEqual(event_line_origin({**e,"timeframe":"15m"}),START+M15)
