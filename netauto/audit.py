"""Orchestrate independent read-only checks against a normalized lab snapshot."""
from .inventory import load_devices, audit_inventory
from .routing import audit_peers, route_summary
from .optics import audit_optics
from .topology import audit_topology
from .services import audit_services
from .models import Finding, require_keys
from .configuration import audit_baselines
from .link_quality import audit_link_quality


def run_audit(snapshot: dict) -> tuple[list[Finding], list[dict]]:
    require_keys(snapshot, "devices", "ports", "hardware", "routes", "peers", "expected_peers",
                 "optics", "links", "circuits", "bundles", "policies", "probes")
    devices = load_devices(snapshot["devices"])
    findings = audit_inventory(devices, snapshot["ports"], snapshot["hardware"])
    findings += audit_peers(snapshot["peers"], snapshot["expected_peers"])
    findings += audit_optics(snapshot["optics"])
    findings += audit_topology({d.name for d in devices}, snapshot["links"])
    findings += audit_services(snapshot["circuits"], snapshot["bundles"], snapshot["policies"], snapshot["probes"])
    findings += audit_link_quality(snapshot.get("link_quality", []))
    findings += audit_baselines(snapshot.get("configuration_baselines", []))
    ordering = {"high": 0, "warning": 1, "info": 2}
    return sorted(findings, key=lambda x: (ordering.get(x.severity, 3), x.domain, x.device, x.subject)), route_summary(snapshot["routes"])
