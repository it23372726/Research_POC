from dataclasses import asdict
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"src"))
from research_poc.engine.reference_runs import allowed_mutation,parse_build,build_run,publish_selection,compatible
from research_poc.engine.reference15 import Settings
from research_poc.engine.primary4 import PrimarySettings

def payload():
    return {"profile":"pine_reference","settings":asdict(Settings(10)),
            "primary_settings":asdict(PrimarySettings())}

class RunTests(unittest.TestCase):
    def test_origin_and_json_guard(self):
        h={"origin":"http://127.0.0.1:5173","content-type":"application/json","x-research-local":"reference"}
        self.assertTrue(allowed_mutation(h))
        for change in ({"origin":"https://external.example"},{"x-research-local":""},{"content-type":"text/plain"}):
            self.assertFalse(allowed_mutation({**h,**change}))

    def test_original_defaults_and_strict_request(self):
        self.assertEqual(parse_build(payload()),("pine_reference",Settings(10),PrimarySettings()))
        p=payload()
        p["settings"]["noise_length"]=3
        with self.assertRaises(ValueError):
            parse_build(p)
        p=payload()
        p["primary_settings"]["hybrid"]="true"
        with self.assertRaises(ValueError):
            parse_build(p)
        with self.assertRaises(ValueError):
            parse_build({**payload(),"unknown":True})

    def test_invalid_fingerprint_rejected_before_filesystem(self):
        with self.assertRaises(ValueError):
            compatible(None,"../elsewhere")

    def test_failed_build_never_publishes(self):
        with patch("research_poc.engine.reference_runs.build",side_effect=RuntimeError("failed")), \
             patch("research_poc.engine.reference_runs.publish_selection") as publish:
            with self.assertRaises(RuntimeError):
                build_run(None,payload())
            publish.assert_not_called()

    def test_index_failure_never_switches_selection(self):
        with patch("research_poc.engine.reference_runs.get_index",return_value=None), \
             patch("research_poc.engine.reference_runs.build_index",side_effect=RuntimeError("failed")), \
             patch("research_poc.engine.reference_runs.atomic_json") as write:
            with self.assertRaises(RuntimeError):
                publish_selection(None)
            write.assert_not_called()
