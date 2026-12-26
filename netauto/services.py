"""L2VPN circuit availability, LACP redundancy, QoS and SLA observations."""
from .models import Finding, require_keys


def audit_services(circuits: list[dict], bundles: list[dict], policies: list[dict],
                   probes: list[dict]) -> list[Finding]:
    result = []
    for c in circuits:
        require_keys(c, "device", "id", "primary_up", "backup_up")
        if not c["primary_up"] and not c["backup_up"]:
            result.append(Finding("high", "services", c["device"], c["id"], "Both L2VPN paths down"))
        elif not (c["primary_up"] and c["backup_up"]):
            result.append(Finding("warning", "services", c["device"], c["id"], "L2VPN redundancy degraded"))
    for b in bundles:
        require_keys(b, "device", "name", "active_members", "minimum_members")
        active, minimum = int(b["active_members"]), int(b["minimum_members"])
        if active < 0 or minimum < 1:
            raise ValueError("Invalid LACP member counts")
        if active < minimum:
            result.append(Finding("high", "services", b["device"], b["name"],
                                  f"LACP active members {active} below minimum {minimum}"))
    for p in policies:
        require_keys(p, "device", "interface", "expected_mbps", "configured_mbps")
        if p["expected_mbps"] != p["configured_mbps"]:
            result.append(Finding("warning", "qos", p["device"], p["interface"], "Configured rate differs from baseline"))
    for probe in probes:
        require_keys(probe, "device", "target", "loss_pct", "latency_ms", "loss_limit_pct", "latency_limit_ms")
        if not 0 <= probe["loss_pct"] <= 100 or probe["latency_ms"] < 0:
            raise ValueError("Invalid probe measurements")
        if (probe["loss_pct"] > probe["loss_limit_pct"]
                or probe["latency_ms"] > probe["latency_limit_ms"]):
            result.append(Finding("warning", "sla", probe["device"], probe["target"], "Probe exceeded SLA threshold"))
    return result
