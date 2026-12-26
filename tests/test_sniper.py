"""SNIPER utilization, graph backend, SQLite and HTML safety tests."""
import importlib.util
import json
from pathlib import Path
import re
import sqlite3
import tempfile
import unittest

from netauto.sniper import graph_statistics, normalize, sniper_html, sqlite_snapshot, utilization, utilization_status

FIXTURE = Path(__file__).resolve().parents[1] / "examples/sniper_topology.json"


class SniperTest(unittest.TestCase):
    def setUp(self):
        self.sample = json.loads(FIXTURE.read_text())

    def test_utilization_thresholds(self):
        for value, expected in [(0, "normal"), (50, "normal"), (50.1, "elevated"),
                                (80, "elevated"), (80.1, "high"), (105, "high"), (None, "unknown")]:
            self.assertEqual(utilization_status(value), expected)
        self.assertEqual(utilization_status(92, False), "down")
        self.assertEqual(utilization(10000, 9200), 92)
        self.assertIsNone(utilization(10000, None))
        with self.assertRaises(ValueError):
            utilization(0, 100)
        with self.assertRaises(ValueError):
            utilization(1000, -1)

    def test_demo_graph(self):
        metrics = graph_statistics(normalize(self.sample))
        self.assertEqual(metrics["routers"], 12)
        self.assertEqual(metrics["links"], 21)
        self.assertEqual(metrics["components"], 1)
        self.assertEqual(metrics["bridge_ids"], ["link-14"])
        self.assertEqual(metrics["status_counts"],
                         {"normal": 10, "elevated": 5, "high": 4, "unknown": 1, "down": 1})

    def test_simulated_bridge_loss(self):
        next(link for link in self.sample["links"] if link["id"] == "link-14")["up"] = False
        metrics = graph_statistics(normalize(self.sample))
        self.assertEqual(metrics["components"], 2)

    def test_invalid_records(self):
        self.sample["links"][0]["a"] = "missing"
        with self.assertRaises(ValueError):
            normalize(self.sample)
        self.sample = json.loads(FIXTURE.read_text())
        self.sample["links"][0]["up"] = "false"
        with self.assertRaises(ValueError):
            normalize(self.sample)

    @unittest.skipUnless(importlib.util.find_spec("networkx"), "optional NetworkX is not installed")
    def test_networkx_parity_including_parallel_links(self):
        # A second access link restores redundancy and tests edge identity.
        pair = dict(next(l for l in self.sample["links"] if l["id"] == "link-14"))
        pair["id"] = "parallel-test"
        self.sample["links"].append(pair)
        normalized = normalize(self.sample)
        a = graph_statistics(normalized)
        b = graph_statistics(normalized, "networkx")
        del a["backend"]
        del b["backend"]
        self.assertEqual(a, b)
        self.assertNotIn("link-14", a["bridge_ids"])

    def test_sqlite_read_only_snapshot(self):
        with tempfile.TemporaryDirectory() as tmp:
            db = Path(tmp) / "lab.sqlite3"
            with sqlite3.connect(db) as conn:
                conn.execute("CREATE TABLE routers (id TEXT,vendor TEXT,region TEXT,group_name TEXT,role TEXT)")
                conn.execute("CREATE TABLE links (id TEXT,a TEXT,b TEXT,interface_a TEXT,interface_b TEXT,capacity_mbps REAL,traffic_mbps REAL,up INTEGER)")
                conn.executemany("INSERT INTO routers VALUES (?,?,?,?,?)", [
                    (r["id"], r["vendor"], r["region"], r["group"], r["role"]) for r in self.sample["routers"]])
                conn.executemany("INSERT INTO links VALUES (?,?,?,?,?,?,?,?)", [
                    tuple(link[k] for k in ("id","a","b","interface_a","interface_b","capacity_mbps","traffic_mbps","up")) for link in self.sample["links"]])
            before = db.read_bytes()
            result = graph_statistics(normalize(sqlite_snapshot(db)))
            self.assertEqual(result["bridge_ids"], ["link-14"])
            self.assertEqual(db.read_bytes(), before)

    def test_html_safe_embedded_data(self):
        self.sample["routers"][0]["role"] = '</script><img src=x onerror=alert(1)>'
        html = sniper_html(self.sample)
        self.assertNotIn("</script><img", html)
        parsed = json.loads(re.search(r'<script type="application/json" id="sniper-data">(.*?)</script>', html, re.DOTALL).group(1))
        self.assertEqual(parsed["routers"][0]["role"], self.sample["routers"][0]["role"])


if __name__ == "__main__":
    unittest.main()
