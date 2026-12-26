import csv
from dataclasses import asdict
import json
from pathlib import Path
import sqlite3
import tempfile
import unittest

from netauto.audit import run_audit
from netauto.collector import collect, COMMANDS
from netauto.configuration import configuration_diff, ChangeProposal, review_plan, audit_baselines
from netauto.link_quality import audit_link_quality
from netauto.inventory import load_devices, audit_inventory
from netauto.models import Finding
from netauto.optics import audit_optics
from netauto.parsers import extract_hostname, extract_routes
from netauto.routing import longest_prefix_match, route_summary, audit_peers
from netauto.services import audit_services
from netauto.storage import export_csv, save_findings
from netauto.telemetry import throughput_mbps
from netauto.topology import audit_topology, components

EXAMPLE = Path(__file__).resolve().parents[1] / "examples/lab_snapshot.json"


class NetworkAutomationTest(unittest.TestCase):
    def setUp(self):
        self.lab = json.loads(EXAMPLE.read_text())
        self.devices = load_devices(self.lab["devices"])

    def test_end_to_end(self):
        findings, summaries = run_audit(self.lab)
        self.assertEqual(len(findings), 16)
        self.assertEqual({f.domain for f in findings},
                         {"capacity", "inventory", "hardware", "routing", "optics", "topology", "services", "qos", "sla", "configuration", "link-quality"})
        self.assertEqual(len(summaries), 3)
        self.assertTrue(all(f.severity in {"high", "warning"} for f in findings))

    def test_unknown_device_reference(self):
        self.lab["optics"][0]["device"] = "missing"
        with self.assertRaisesRegex(ValueError, "unknown device"):
            run_audit(self.lab)

    def test_reject_string_status(self):
        self.lab["ports"][0]["oper_up"] = "false"
        with self.assertRaisesRegex(ValueError, "true or false"):
            run_audit(self.lab)

    def test_reject_invalid_probe_threshold(self):
        self.lab["probes"][0]["loss_limit_pct"] = 110
        with self.assertRaises(ValueError):
            run_audit(self.lab)

    def test_store_routes(self):
        with tempfile.TemporaryDirectory() as path:
            db = Path(path) / "report.db"
            save_findings(db, [], self.lab["routes"])
            save_findings(db, [], self.lab["routes"][:1])
            with sqlite3.connect(db) as conn:
                rows = conn.execute("SELECT prefix FROM routes").fetchall()
                self.assertEqual(rows, [("203.0.113.0/24",)])

    def test_inventory_duplicate_ip(self):
        ports = self.lab["ports"][:2]
        ports[1]["address"] = ports[0]["address"]
        findings = audit_inventory(self.devices, ports, [])
        self.assertTrue(any("Duplicate IP" in f.message for f in findings))

    def test_inventory_invalid_capacity(self):
        self.lab["ports"][0]["capacity_mbps"] = 0
        with self.assertRaises(ValueError):
            audit_inventory(self.devices, self.lab["ports"], [])

    def test_route_lookup(self):
        match = longest_prefix_match(self.lab["routes"], "lab-pe-01", "203.0.113.66")
        self.assertEqual(match[0]["prefix"], "203.0.113.64/26")
        self.assertEqual(longest_prefix_match(self.lab["routes"], "missing", "192.0.2.1"), [])
        self.assertEqual(longest_prefix_match(self.lab["routes"], "lab-pe-01", "2001:db8::1"), [])

    def test_route_summary_deduplicates(self):
        row = self.lab["routes"][0]
        self.assertEqual(route_summary([row, row])[0]["prefixes"], 1)

    def test_peer_baseline(self):
        findings = audit_peers(self.lab["peers"], self.lab["expected_peers"])
        self.assertEqual(len(findings), 2)
        self.assertTrue(any("missing" in f.message for f in findings))

    def test_optical_threshold(self):
        self.assertEqual(len(audit_optics(self.lab["optics"])), 2)
        self.lab["optics"][0]["low_dbm"] = 2
        with self.assertRaises(ValueError):
            audit_optics(self.lab["optics"])

    def test_topology_parallel_links(self):
        nodes = {"a", "b"}
        links = [{"a":"a","b":"b","up":True}, {"a":"a","b":"b","up":True}]
        self.assertEqual(audit_topology(nodes, links), [])
        self.assertEqual(len(components(nodes, [])), 2)

    def test_l2vpn_and_lacp(self):
        result = audit_services(self.lab["circuits"], self.lab["bundles"], [], [])
        self.assertEqual([x.severity for x in result], ["warning", "high"])

    def test_link_quality_and_policy(self):
        findings = audit_link_quality(self.lab["link_quality"])
        self.assertEqual(len(findings), 1)
        self.assertIn("IGP metric", findings[0].message)
        self.assertEqual(len(audit_baselines(self.lab["configuration_baselines"])), 1)

    def test_proposal_never_executes(self):
        p = review_plan(ChangeProposal("lab", "upgrade", {"rate":100}, {"rate":200}))
        self.assertFalse(p["execution_enabled"])
        self.assertEqual(p["rollback"], {"rate":100})
        self.assertIn("-rate 100", configuration_diff("rate 100\n", "rate 200\n"))

    def test_change_plan_missing_field(self):
        plan = review_plan(ChangeProposal("lab", "add nullable field", {}, {"policy": None}))
        self.assertIn("policy", plan["changes"])
        self.assertFalse(plan["changes"]["policy"]["before_present"])
        self.assertEqual(plan["rollback_remove"], ["policy"])

    def test_collect_fake_transport(self):
        closed = []
        class Fake:
            def __init__(self, device):
                self.device = device
            def send_command(self, command, **kwargs):
                return "synthetic output"
            def disconnect(self):
                closed.append(self.device.name)
        results = collect(self.devices, Fake, workers=2)
        self.assertEqual(len(results), 3)
        self.assertEqual(set(closed), {d.name for d in self.devices})
        self.assertEqual(set(results[0].outputs), set(COMMANDS[self.devices[0].vendor]))

    def test_collect_failure_isolated(self):
        def fail(device):
            raise TimeoutError("unpublished connection details")
        results = collect(self.devices, fail)
        self.assertTrue(all(r.error == "TimeoutError" and not r.outputs for r in results))

    def test_storage_and_csv_safety(self):
        findings = [Finding("warning", "qos", "lab", "=1+1", "demo")]
        with tempfile.TemporaryDirectory() as path:
            db, csv_path = Path(path) / "findings.db", Path(path) / "findings.csv"
            save_findings(db, findings)
            save_findings(db, findings)
            with sqlite3.connect(db) as conn:
                self.assertEqual(conn.execute("SELECT COUNT(*) FROM findings").fetchone()[0], 1)
            export_csv(csv_path, findings)
            with csv_path.open() as file:
                self.assertEqual(next(csv.DictReader(file))["subject"], "'=1+1")

    def test_throughput_counter(self):
        self.assertEqual(throughput_mbps(0, 1000000, 2), 4)
        self.assertIsNone(throughput_mbps(10, 5, 1))
        with self.assertRaises(ValueError):
            throughput_mbps(1, 2, 0)

    def test_vendor_hostname_examples(self):
        self.assertEqual(extract_hostname("sysname lab-a\n", "huawei"), "lab-a")
        self.assertEqual(extract_hostname("set system host-name lab-b\n", "juniper"), "lab-b")
        self.assertEqual(extract_hostname("hostname lab-c\n", "zte"), "lab-c")
        with self.assertRaises(ValueError):
            extract_hostname("not a hostname", "juniper")

    def test_interchange_route_parser(self):
        rows = extract_routes("BGP 203.0.113.7/24 192.0.2.7\n", "lab")
        self.assertEqual(rows[0]["prefix"], "203.0.113.0/24")
        with self.assertRaises(ValueError):
            extract_routes("invalid", "lab")


if __name__ == "__main__":
    unittest.main()
