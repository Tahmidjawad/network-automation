"""Tests for larger synthetic networks, incident comparisons and HTML reporting."""
import json
from pathlib import Path
from random import Random
import re
import tempfile
import unittest

from netauto.audit import run_audit
from netauto.benchmark import benchmark, benchmark_collection
from netauto.collector import collect
from netauto.dashboard import dashboard_html, write_dashboard
from netauto.inventory import load_devices
from netauto.scenarios import SCENARIOS, compare_scenario
from netauto.synthetic import make_snapshot
from netauto.topology import bridge_edges, components


class AdvancedPortfolioTest(unittest.TestCase):
    def test_graph_bridges_match_naive_algorithm(self):
        # Check random small multigraphs against the simpler reference algorithm.
        rng = Random(7)
        nodes = {str(i) for i in range(8)}
        ordered = sorted(nodes)
        for _ in range(20):
            links = []
            for _ in range(14):
                a, b = rng.sample(ordered, 2)
                links.append({"a": a, "b": b, "up": rng.random() > .2})
            before = len(components(nodes, links))
            reference = {i for i, link in enumerate(links)
                         if link["up"] and len(components(nodes, links[:i]+links[i+1:])) > before}
            actual, count = bridge_edges(nodes, links)
            self.assertEqual((actual, count), (reference, before))

    def test_deep_graph_no_recursion_failure(self):
        nodes = {str(i) for i in range(2500)}
        links = [{"a": str(i), "b": str(i+1), "up": True} for i in range(2499)]
        bridges, count = bridge_edges(nodes, links)
        self.assertEqual((len(bridges), count), (2499, 1))

    def test_synthetic_snapshot_reproducibility(self):
        a = make_snapshot(20, 4)
        self.assertEqual(a, make_snapshot(20, 4))
        self.assertEqual(len(a["ports"]), 80)
        findings, _ = run_audit(a)
        self.assertEqual(findings, [])

    def test_faults_and_benchmark(self):
        result = benchmark(20, 4, 2)
        self.assertEqual(result["ports"], 80)
        self.assertEqual(len(result["audit_seconds"]), 2)
        self.assertGreater(result["findings"]["high"], 0)

    def test_mock_collection_benchmark(self):
        result = benchmark_collection(6, 2, 0)
        self.assertEqual(result["failed_collections"], 0)
        self.assertEqual(result["devices"], 6)
        self.assertEqual(result["workers"], 2)

    def test_scenarios_resolve_expected_findings(self):
        expected = {"aggregation": "topology", "igp": "link-quality",
                    "bgp": "routing", "l2vpn": "services"}
        for name in SCENARIOS:
            result = compare_scenario(name)
            self.assertGreater(result["before_count"], 0)
            self.assertEqual(result["after_count"], 0)
            self.assertIn(expected[name], {f["domain"] for f in result["resolved"]})

    def test_dashboard_contains_data_and_escaped_markup(self):
        snap = make_snapshot(6, 4, faults=True)
        snap["configuration_baselines"][0].update(subject='</script><img src=x onerror=alert(1)>', observed=200)
        html = dashboard_html(snap)
        self.assertNotIn("</script><img", html)
        self.assertNotIn("__PAYLOAD__", html)
        payload = re.search(r'<script type="application/json" id="snapshot-data">(.*?)</script>',
                            html, re.DOTALL).group(1)
        parsed = json.loads(payload)
        self.assertTrue(any(f["subject"].startswith("</script>") for f in parsed["findings"]))
        with tempfile.TemporaryDirectory() as path:
            target = Path(path) / "report" / "dashboard.html"
            write_dashboard(snap, target)
            self.assertEqual(target.read_text(), html)

    def test_retry_transient_failure(self):
        device = load_devices(make_snapshot(3, 1)["devices"])[0]
        attempts = 0
        closed = []
        class Fake:
            def send_command(self, command, **kwargs):
                return "offline example"
            def disconnect(self):
                closed.append(True)
        def connect(_):
            nonlocal attempts
            attempts += 1
            if attempts == 1:
                raise TimeoutError("private details")
            return Fake()
        result = collect([device], connect, retries=1, backoff_seconds=0)[0]
        self.assertIsNone(result.error)
        self.assertEqual(result.attempts, 2)
        self.assertEqual(closed, [True])

    def test_no_retry_unclassified_failure(self):
        device = load_devices(make_snapshot(3, 1)["devices"])[0]
        def fail(_):
            raise ValueError("private details")
        result = collect([device], fail, retries=3, backoff_seconds=0)[0]
        self.assertEqual((result.error, result.attempts), ("ValueError", 1))


if __name__ == "__main__":
    unittest.main()
