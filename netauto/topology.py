"""LLDP/NNI topology validation, disconnected components and path resilience."""
from collections import defaultdict, deque
from .models import Finding, require_keys, require_boolean


def components(nodes: set[str], links: list[dict]) -> list[set[str]]:
    adjacency: dict[str, set[str]] = defaultdict(set)
    for link in links:
        require_keys(link, "a", "b", "up")
        require_boolean(link, "up")
        a, b = link["a"], link["b"]
        if a not in nodes or b not in nodes or a == b:
            raise ValueError("Invalid link endpoints")
        if link["up"]:
            adjacency[a].add(b)
            adjacency[b].add(a)
    remaining = set(nodes)
    groups = []
    while remaining:
        start = min(remaining)
        discovered = {start}
        queue = deque([start])
        while queue:
            for neighbor in adjacency[queue.popleft()] - discovered:
                discovered.add(neighbor)
                queue.append(neighbor)
        groups.append(discovered)
        remaining -= discovered
    return groups


def audit_topology(nodes: set[str], links: list[dict]) -> list[Finding]:
    baseline = components(nodes, links)
    result = []
    if len(baseline) > 1:
        result.append(Finding("high", "topology", "network", "connectivity",
                              f"{len(baseline)} disconnected components"))
    for n, link in enumerate(links):
        a, b = link["a"], link["b"]
        subject = link.get("name", f"{a} to {b}")
        if not link["up"]:
            result.append(Finding("high", "topology", a, subject, "NNI link down"))
            continue
        # Simulate one link failure; parallel links remain available.
        if len(components(nodes, links[:n] + links[n+1:])) > len(baseline):
            result.append(Finding("warning", "topology", a, subject, "Single-link failure partitions topology"))
    return result
