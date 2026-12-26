"""L2VPN circuit availability, LACP redundancy, QoS and SLA observations."""
from math import isfinite

from .models import Finding, require_keys, require_boolean


def audit_services(circuits: list[dict], bundles: list[dict], policies: list[dict],
                   probes: list[dict]) -> list[Finding]:
    result = []
    for c in circuits:
        require_keys(c, "device", "id", "primary_up", "backup_up")
        require_boolean(c, "primary_up", "backup_up")
        if not c["primary_up"] and not c["backup_up"]:
            result.append(Finding("high", "services", c["device"], c["id"], "Both L2VPN paths down"))
        elif not (c["primary_up"] and c["backup_up"]):
            result.append(Finding("warning", "services", c["device"], c["id"], "L2VPN redundancy degraded"))
    for b in bundles:
        require_keys(b, "device", "name", "active_members", "minimum_members")
        active, minimum = b["active_members"], b["minimum_members"]
        if type(active) is not int or type(minimum) is not int or active < 0 or minimum < 1:
            raise ValueError("Invalid LACP member counts")
        if active < minimum:
            result.append(Finding("high", "services", b["device"], b["name"],
                                  f"LACP active members {active} below minimum {minimum}"))
    for p in policies:
        require_keys(p, "device", "interface", "expected_mbps", "configured_mbps")
        expected, actual = float(p["expected_mbps"]), float(p["configured_mbps"])
        if not all(map(isfinite, (expected, actual))) or min(expected, actual) < 0:
            raise ValueError("Invalid QoS policy rates")
        if expected != actual:
            result.append(Finding("warning", "qos", p["device"], p["interface"], "Configured rate differs from baseline"))
    for probe in probes:
        require_keys(probe, "device", "target", "loss_pct", "latency_ms", "loss_limit_pct", "latency_limit_ms")
        loss, latency, max_loss, max_latency = map(float, (probe["loss_pct"], probe["latency_ms"],
                                                          probe["loss_limit_pct"], probe["latency_limit_ms"]))
        if (not all(map(isfinite, (loss, latency, max_loss, max_latency)))
                or not 0 <= loss <= 100 or not 0 <= max_loss <= 100
                or min(latency, max_latency) < 0):
            raise ValueError("Invalid probe measurements")
        if loss > max_loss or latency > max_latency:
            result.append(Finding("warning", "sla", probe["device"], probe["target"], "Probe exceeded SLA threshold"))
    return result
