"""Run independent checks against a normalized lab snapshot."""
from .inventory import load_devices, audit_inventory
from .routing import audit_peers, route_summary
from .optics import audit_optics
from .topology import audit_topology
from .services import audit_services
from .models import Finding, require_keys
from .configuration import audit_baselines
from .link_quality import audit_link_quality

REQUIRED_SECTIONS = ("devices", "ports", "hardware", "routes", "peers", "expected_peers",
                     "optics", "links", "circuits", "bundles", "policies", "probes")
OPTIONAL_SECTIONS = ("link_quality", "configuration_baselines")


def run_audit(snapshot: dict) -> tuple[list[Finding], list[dict]]:
    require_keys(snapshot, *REQUIRED_SECTIONS)
    for section in REQUIRED_SECTIONS + OPTIONAL_SECTIONS:
        rows = snapshot.get(section, [])
        if not isinstance(rows, list) or not all(isinstance(row, dict) for row in rows):
            raise ValueError(f"{section} must be a list of records")

    devices = load_devices(snapshot["devices"])
    names = {device.name for device in devices}
    # Validate which device owns each observation before running the checks.
    for section in REQUIRED_SECTIONS + OPTIONAL_SECTIONS:
        if section in {"devices", "links"}:
            continue
        for row in snapshot.get(section, []):
            require_keys(row, "device")
            if row["device"] not in names:
                raise ValueError(f"{section}: unknown device {row['device']}")

    findings = audit_inventory(devices, snapshot["ports"], snapshot["hardware"])
    findings += audit_peers(snapshot["peers"], snapshot["expected_peers"])
    findings += audit_optics(snapshot["optics"])
    findings += audit_topology(names, snapshot["links"])
    findings += audit_services(snapshot["circuits"], snapshot["bundles"], snapshot["policies"], snapshot["probes"])
    findings += audit_link_quality(snapshot.get("link_quality", []))
    findings += audit_baselines(snapshot.get("configuration_baselines", []))
    ordering = {"high": 0, "warning": 1, "info": 2}
    sorted_findings = sorted(findings, key=lambda x: (ordering.get(x.severity, 3), x.domain, x.device, x.subject))
    return sorted_findings, route_summary(snapshot["routes"])
