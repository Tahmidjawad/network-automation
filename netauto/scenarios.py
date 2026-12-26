"""Small incident and recovery exercises using fictional lab data."""
from copy import deepcopy
from dataclasses import asdict

from .audit import run_audit
from .synthetic import make_snapshot

SCENARIOS = {
    "aggregation": "Aggregation migration: one NNI path is unavailable during a review",
    "igp": "IGP metric drift and degraded link quality",
    "bgp": "BGP peer missing from its expected state",
    "l2vpn": "MPLS L2VPN and LACP redundancy loss",
}


def scenario_snapshots(name: str) -> tuple[dict, dict]:
    """Return incident and recovered snapshots; no configuration is sent."""
    if name not in SCENARIOS:
        raise ValueError(f"Unknown scenario: {name}")
    recovered = make_snapshot(6, 4)
    incident = deepcopy(recovered)
    if name == "aggregation":
        incident["links"][0]["up"] = False
        incident["ports"][0]["oper_up"] = False
        incident["ports"][0]["traffic_mbps"] = 0
    elif name == "igp":
        incident["link_quality"][0].update(configured_metric=40, latency_ms=45, loss_pct=2)
    elif name == "bgp":
        incident["peers"][2]["state"] = "idle"
    elif name == "l2vpn":
        incident["circuits"][0]["backup_up"] = False
        incident["bundles"][0]["active_members"] = 1
    return incident, recovered


def compare_scenario(name: str) -> dict:
    incident, recovered = scenario_snapshots(name)
    before, _ = run_audit(incident)
    after, _ = run_audit(recovered)
    before_set, after_set = set(before), set(after)
    return {
        "scenario": name,
        "description": SCENARIOS[name],
        "data": "synthetic lab snapshots",
        "before_count": len(before),
        "after_count": len(after),
        "resolved": [asdict(f) for f in before if f not in after_set],
        "introduced": [asdict(f) for f in after if f not in before_set],
        "remaining": [asdict(f) for f in after if f in before_set],
    }
