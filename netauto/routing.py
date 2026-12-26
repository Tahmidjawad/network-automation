"""Offline route-table, IGP, BGP and MPLS LDP checks."""
from collections import defaultdict
from ipaddress import ip_network, ip_address
from .models import Finding, require_keys


def route_summary(routes: list[dict]) -> list[dict]:
    """Summarize route counts by router and protocol; canonicalize prefixes."""
    counts: dict[tuple[str, str], set[str]] = defaultdict(set)
    for route in routes:
        require_keys(route, "device", "protocol", "prefix", "next_hop")
        ip_address(route["next_hop"])
        prefix = str(ip_network(route["prefix"], strict=False))
        counts[(route["device"], route["protocol"].upper())].add(prefix)
    return [{"device": device, "protocol": protocol, "prefixes": len(prefixes)}
            for (device, protocol), prefixes in sorted(counts.items())]


def longest_prefix_match(routes: list[dict], device: str, address: str) -> list[dict]:
    """Return all equally specific routes, preserving ECMP alternatives."""
    target = ip_address(address)
    alternatives = []
    for route in routes:
        if route["device"] != device:
            continue
        network = ip_network(route["prefix"], strict=False)
        if network.version == target.version and target in network:
            alternatives.append((network.prefixlen, route))
    if not alternatives:
        return []
    specificity = max(item[0] for item in alternatives)
    return [route for length, route in alternatives if length == specificity]


def audit_peers(peers: list[dict], expected_peers: list[dict]) -> list[Finding]:
    """Compare actual protocol state against an explicitly supplied baseline."""
    key = lambda row: (row["device"], row["peer"], row["protocol"].upper())
    observed = {}
    for peer in peers:
        require_keys(peer, "device", "peer", "protocol", "state")
        if key(peer) in observed:
            raise ValueError(f"Duplicate peer record: {key(peer)}")
        observed[key(peer)] = peer
    result = []
    expected_keys = set()
    for expectation in expected_peers:
        require_keys(expectation, "device", "peer", "protocol")
        expected = key(expectation)
        if expected in expected_keys:
            raise ValueError(f"Duplicate expected peer: {expected}")
        expected_keys.add(expected)
        device, peer, protocol = expected
        row = observed.get(expected)
        if row is None:
            result.append(Finding("high", "routing", device, f"{protocol}:{peer}", "Expected peer missing"))
        elif row["state"].lower() not in {"up", "established", "full", "operational"}:
            result.append(Finding("high", "routing", device, f"{protocol}:{peer}", f"Peer state: {row['state']}"))
    for device, peer, protocol in sorted(observed.keys() - expected_keys):
        result.append(Finding("warning", "routing", device, f"{protocol}:{peer}", "Peer not in expected baseline"))
    return result
