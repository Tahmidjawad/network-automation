"""Generate repeatable fictional networks for testing and demonstrations."""
from ipaddress import IPv6Address
from random import Random


def make_snapshot(devices: int = 12, ports_per_device: int = 12,
                  seed: int = 42, faults: bool = False) -> dict:
    """Create a ring topology with documentation-only IPv6 management addresses.

    The counts and injected failures are synthetic, not captured from a network.
    """
    if not 3 <= devices <= 20_000 or not 1 <= ports_per_device <= 48:
        raise ValueError("Use 3 to 20,000 devices and 1 to 48 ports per device")
    rng = Random(seed)
    snap = {k: [] for k in ("devices", "ports", "hardware", "routes", "peers",
                            "expected_peers", "optics", "links", "circuits", "bundles",
                            "policies", "probes", "link_quality", "configuration_baselines")}
    names = [f"lab-{i+1:05d}" for i in range(devices)]
    vendors = ("huawei", "juniper", "zte")
    base = int(IPv6Address("2001:db8:1::"))
    for i, name in enumerate(names):
        next_name = names[(i + 1) % devices]
        vendor = vendors[i % len(vendors)]
        snap["devices"].append(dict(name=name, address=str(IPv6Address(base + i + 1)),
                                   vendor=vendor, model=f"lab-router-{vendor}", serial=f"LAB-{i+1:05d}",
                                   version="lab-1.0"))
        snap["hardware"].append(dict(device=name, slot="power-1", state="ok"))
        for j in range(ports_per_device):
            cap = 10_000 if j < 2 else 1_000
            traffic = round(cap * rng.uniform(.05, .65), 2)
            snap["ports"].append(dict(device=name, name=f"port-{j+1}", admin_up=True, oper_up=True,
                                     capacity_mbps=cap, traffic_mbps=traffic))
        snap["links"].append(dict(a=name, b=next_name, name=f"nni-{i+1}", up=True))
        for protocol, state in (("ISIS", "up"), ("LDP", "operational"), ("BGP", "established")):
            expected = dict(device=name, peer=next_name, protocol=protocol)
            snap["expected_peers"].append(expected)
            snap["peers"].append(dict(**expected, state=state))
        snap["routes"].append(dict(device=name, protocol="ISIS",
                                   prefix=f"2001:db8:{i+2:x}::/48",
                                   next_hop=str(IPv6Address(base + (i+1)%devices + 1))))
        snap["optics"].append(dict(device=name, interface="port-1", rx_dbm=-9, low_dbm=-18,
                                 high_dbm=-2, peer_tx_dbm=-3, max_loss_db=10))
        snap["circuits"].append(dict(device=name, id=f"lab-vpn-{i+1}", primary_up=True, backup_up=True))
        snap["bundles"].append(dict(device=name, name="lab-lag", active_members=2, minimum_members=2))
        snap["policies"].append(dict(device=name, interface="port-1", expected_mbps=1000, configured_mbps=1000))
        snap["probes"].append(dict(device=name, target=next_name, loss_pct=.1, latency_ms=10,
                                 loss_limit_pct=1, latency_limit_ms=30))
        snap["link_quality"].append(dict(device=name, link=f"nni-{i+1}", configured_metric=20, expected_metric=20,
                                       latency_ms=10, loss_pct=.1, latency_limit_ms=30, loss_limit_pct=1))
        snap["configuration_baselines"].append(dict(device=name, subject="training-vlan", expected=100, observed=100))
    if faults:
        # A controlled mix of problems lets a reviewer reproduce the same findings.
        snap["links"][0]["up"] = False
        for i in range(0, devices, 97):
            snap["optics"][i]["rx_dbm"] = -22
            snap["circuits"][i]["backup_up"] = False
            snap["peers"][3*i+2]["state"] = "idle"
            snap["link_quality"][i]["configured_metric"] = 40
            snap["ports"][i*ports_per_device]["traffic_mbps"] = 9500
    return snap
