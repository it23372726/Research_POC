import unittest
from types import SimpleNamespace
from unittest.mock import patch
from fastapi.testclient import TestClient
from research_poc.api.app import create_app
from test_smc_external_workspace import index


class ExternalApiTests(unittest.TestCase):
    def test_cached_method_selection_and_rewind(self):
        pw, minute = index(), index("minute_pw")
        view = SimpleNamespace(store=SimpleNamespace(cutoff=pw.end))
        client = TestClient(create_app(view))
        def request(engine, cutoff):
            r = client.get("/api/engine", params={"engine_id": engine, "start_ms": 0,
                           "end_ms": pw.end, "as_of_ms": cutoff})
            self.assertEqual(r.status_code, 200, r.text)
            return r.json()
        with patch("research_poc.smc.external_workspace.build",
                   side_effect=lambda view, name: pw if name == "external-pw" else minute) as build:
            self.assertEqual(request("external-pw", pw.end), pw.project(0, pw.end, pw.end))
            self.assertEqual(request("external-pw", 3600000), pw.project(0, pw.end, 3600000))
            self.assertEqual(request("external-minute-pw", pw.end), minute.project(0, pw.end, pw.end))
            self.assertEqual(request("external-pw", pw.end), pw.project(0, pw.end, pw.end))
            self.assertEqual(build.call_count, 2)
