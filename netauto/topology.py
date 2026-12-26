"""LLDP/NNI topology validation, disconnected components and path resilience."""
from collections import deque

from .models import Finding, require_boolean, require_keys


def _adjacency(nodes: set[str], links: list[dict]) -> dict[str, list[tuple[str, int]]]:
    adjacency = {node: [] for node in nodes}
    for edge_id, link in enumerate(links):
        require_keys(link, "a", "b", "up")
        require_boolean(link, "up")
        a, b = link["a"], link["b"]
        if a not in nodes or b not in nodes or a == b:
            raise ValueError("Invalid link endpoints")
        if link["up"]:
            adjacency[a].append((b, edge_id))
            adjacency[b].append((a, edge_id))
    return adjacency


def components(nodes: set[str], links: list[dict]) -> list[set[str]]:
    adjacency = _adjacency(nodes, links)
    remaining = set(nodes)
    groups = []
    for start in sorted(nodes):
        if start not in remaining:
            continue
        discovered = {start}
        queue = deque([start])
        while queue:
            for neighbor, _ in adjacency[queue.popleft()]:
                if neighbor not in discovered:
                    discovered.add(neighbor)
                    queue.append(neighbor)
        groups.append(discovered)
        remaining -= discovered
    return groups


def bridge_edges(nodes: set[str], links: list[dict]) -> tuple[set[int], int]:
    """Find single points of failure in one graph traversal.

    A bridge is an edge whose removal increases the number of connected
    components. Tracking edge IDs rather than parent nodes handles parallel
    links correctly. An explicit stack avoids recursion limits for large labs.
    """
    adjacency = _adjacency(nodes, links)
    discovered: dict[str, int] = {}
    low: dict[str, int] = {}
    bridges: set[int] = set()
    clock = 0
    count = 0
    for start in sorted(nodes):
        if start in discovered:
            continue
        count += 1
        discovered[start] = low[start] = clock
        clock += 1
        stack = [(start, None, None, iter(adjacency[start]))]
        while stack:
            node, parent, parent_edge, neighbors = stack[-1]
            try:
                neighbor, edge_id = next(neighbors)
            except StopIteration:
                stack.pop()
                if parent is not None:
                    low[parent] = min(low[parent], low[node])
                    if low[node] > discovered[parent]:
                        bridges.add(parent_edge)
                continue

            if edge_id == parent_edge:
                continue
            if neighbor in discovered:
                low[node] = min(low[node], discovered[neighbor])
                continue
            discovered[neighbor] = low[neighbor] = clock
            clock += 1
            stack.append((neighbor, node, edge_id, iter(adjacency[neighbor])))
    return bridges, count


def audit_topology(nodes: set[str], links: list[dict]) -> list[Finding]:
    bridges, count = bridge_edges(nodes, links)
    result = []
    if count > 1:
        result.append(Finding("high", "topology", "network", "connectivity",
                              f"{count} disconnected components"))
    for n, link in enumerate(links):
        a, b = link["a"], link["b"]
        subject = link.get("name", f"{a} to {b}")
        if not link["up"]:
            result.append(Finding("high", "topology", a, subject, "NNI link down"))
        elif n in bridges:
            result.append(Finding("warning", "topology", a, subject, "Single-link failure partitions topology"))
    return result
