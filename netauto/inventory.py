"""Device inventory, hardware/serial checks, port capacity and duplicate IP audit."""
from collections import defaultdict
from ipaddress import ip_address, ip_interface
from math import isfinite

from .models import Device, Finding, require_keys, require_boolean


def load_devices(rows: list[dict]) -> list[Device]:
    devices = [Device(**row) for row in rows]
    if len({device.name for device in devices}) != len(devices):
        raise ValueError("Device names must be unique")
    return devices


def audit_inventory(devices: list[Device], ports: list[dict], hardware: list[dict],
                    utilization_limit: float = 80.0) -> list[Finding]:
    if not 0 < utilization_limit <= 100:
        raise ValueError("Utilization limit must be within (0, 100]")
    findings = []
    owners: dict[str, set[str]] = defaultdict(set)
    serials: dict[str, set[str]] = defaultdict(set)
    devices_by_name = {d.name: d for d in devices}
    for d in devices:
        owners[str(ip_address(d.address))].add(d.name)
        if d.serial:
            serials[d.serial].add(d.name)

    seen_ports = set()
    for port in ports:
        require_keys(port, "device", "name", "admin_up", "oper_up", "capacity_mbps", "traffic_mbps")
        require_boolean(port, "admin_up", "oper_up")
        device, name = port["device"], port["name"]
        if (device, name) in seen_ports:
            raise ValueError(f"Duplicate port record: {device}:{name}")
        seen_ports.add((device, name))
        if device not in devices_by_name:
            raise ValueError(f"Unknown device: {device}")
        cap, traffic = float(port["capacity_mbps"]), float(port["traffic_mbps"])
        if not all(map(isfinite, (cap, traffic))) or cap <= 0 or traffic < 0:
            raise ValueError("Capacity must be positive; traffic must be nonnegative and finite")
        if port.get("address"):
            owners[str(ip_interface(port["address"]).ip)].add(f"{device}:{name}")
        if port["admin_up"] and not port["oper_up"]:
            findings.append(Finding("high", "inventory", device, name, "Administratively up, operationally down"))
        percent = 100 * traffic / cap
        if percent >= utilization_limit:
            findings.append(Finding("warning", "capacity", device, name, f"Utilization {percent:.1f}%"))

    for serial, names in sorted(serials.items()):
        if len(names) > 1:
            findings.append(Finding("warning", "inventory", ", ".join(sorted(names)), "serial", f"Duplicate serial {serial}"))
    for address, names in sorted(owners.items()):
        if len(names) > 1:
            findings.append(Finding("high", "inventory", ", ".join(sorted(names)), "address", f"Duplicate IP {address}"))
    for component in hardware:
        require_keys(component, "device", "slot", "state")
        if component["device"] not in devices_by_name:
            raise ValueError(f"Unknown device: {component['device']}")
        if component["state"].lower() != "ok":
            findings.append(Finding("warning", "hardware", component["device"], component["slot"],
                                    f"Component state: {component['state']}"))
    return findings
