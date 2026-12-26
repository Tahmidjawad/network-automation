"""SNIPER: offline group and region topology analysis using fictional lab data.

The optional NetworkX backend and built-in backend produce the same graph
metrics. Neither backend connects to a device or changes a configuration.
"""
from collections import Counter
import json
from math import isfinite
from pathlib import Path
import re
import sqlite3

from .models import require_boolean, require_keys
from .topology import bridge_edges

TEMPLATE = Path(__file__).with_name("sniper_template.html")


def utilization(capacity_mbps: float, traffic_mbps: float | None) -> float | None:
    """Return percent utilization, preserving unavailable measurements."""
    capacity = float(capacity_mbps)
    if not isfinite(capacity) or capacity <= 0:
        raise ValueError("Link capacity must be positive and finite")
    if traffic_mbps is None:
        return None
    traffic = float(traffic_mbps)
    if not isfinite(traffic) or traffic < 0:
        raise ValueError("Link traffic must be nonnegative and finite")
    return 100 * traffic / capacity


def utilization_status(percent: float | None, up: bool = True) -> str:
    """Color thresholds match the generalized SNIPER utilization workflow."""
    if not up:
        return "down"
    if percent is None:
        return "unknown"
    if percent > 80:
        return "high"
    if percent > 50:
        return "elevated"
    return "normal"


def normalize(snapshot: dict) -> dict:
    """Validate the portable data contract and compute each link's utilization."""
    require_keys(snapshot, "routers", "links")
    if not isinstance(snapshot["routers"], list) or not isinstance(snapshot["links"], list):
        raise ValueError("Routers and links must be arrays")
    if not 1 <= len(snapshot["routers"]) <= 150:
        raise ValueError("The interactive viewer supports 1 to 150 routers per snapshot")
    if len(snapshot["links"]) > 600:
        raise ValueError("The interactive viewer supports up to 600 links")
    routers = []
    ids = set()
    for r in snapshot["routers"]:
        require_keys(r, "id", "vendor", "region", "group", "role")
        if not all(isinstance(r[k], str) and r[k].strip() for k in ("id", "vendor", "region", "group", "role")):
            raise ValueError("Router fields must be nonempty strings")
        if r["id"] in ids:
            raise ValueError("Duplicate router ID")
        ids.add(r["id"])
        router = {key: r[key] for key in ("id", "vendor", "region", "group", "role")}
        # An optional layout makes a deliberate diagram reproducible.
        if "x" in r or "y" in r:
            require_keys(r, "x", "y")
            x, y = float(r["x"]), float(r["y"])
            if not all(isfinite(v) and 0 <= v <= 1 for v in (x, y)):
                raise ValueError("Router layout coordinates must be between 0 and 1")
            router.update(x=x, y=y)
        routers.append(router)
    seen = set()
    links = []
    for link in snapshot["links"]:
        require_keys(link, "id", "a", "b", "interface_a", "interface_b", "capacity_mbps", "traffic_mbps", "up")
        require_boolean(link, "up")
        if not all(isinstance(link[k], str) and link[k].strip() for k in ("id", "a", "b", "interface_a", "interface_b")):
            raise ValueError("Link IDs and interfaces must be nonempty strings")
        if link["id"] in seen or link["a"] == link["b"] or not {link["a"], link["b"]} <= ids:
            raise ValueError("Duplicate link ID or invalid endpoints")
        seen.add(link["id"])
        percent = utilization(link["capacity_mbps"], link["traffic_mbps"])
        links.append({**{k: link[k] for k in ("id", "a", "b", "interface_a", "interface_b", "up")},
                      "capacity_mbps": float(link["capacity_mbps"]),
                      "traffic_mbps": None if link["traffic_mbps"] is None else float(link["traffic_mbps"]),
                      "utilization": percent,
                      "status": utilization_status(percent, link["up"])})
    return {"routers": routers, "links": links}


def graph_statistics(snapshot: dict, backend: str = "builtin") -> dict:
    """Count components and identify bridge links under the observed link state.

    NetworkX is optional; the default graph implementation is dependency-free.
    Both implementations track parallel links rather than collapsing them.
    """
    nodes = {r["id"] for r in snapshot["routers"]}
    links = snapshot["links"]
    if backend == "builtin":
        bridges, components = bridge_edges(nodes, links)
        bridge_ids = sorted(links[i]["id"] for i in bridges)
    elif backend == "networkx":
        try:
            import networkx as nx
        except ImportError as exc:
            raise RuntimeError('Install the optional graph extra: pip install -e ".[graph]"') from exc
        graph = nx.MultiGraph()
        graph.add_nodes_from(nodes)
        for link in links:
            if link["up"]:
                graph.add_edge(link["a"], link["b"], key=link["id"])
        components = nx.number_connected_components(graph)
        # A bridge in a simple projection is a true physical bridge only if
        # there is exactly one operational link between the two endpoints.
        bridge_ids = sorted(next(iter(graph[a][b]))
                            for a, b in nx.bridges(nx.Graph(graph))
                            if graph.number_of_edges(a, b) == 1)
    else:
        raise ValueError("Unknown graph backend")
    counts = Counter(link["status"] for link in links)
    return {"backend": backend, "routers": len(nodes), "links": len(links),
            "components": components, "bridge_ids": bridge_ids,
            "status_counts": {k: counts[k] for k in ("normal", "elevated", "high", "unknown", "down")}}


def sqlite_snapshot(path: Path) -> dict:
    """Read the documented local SQLite tables in read-only mode."""
    if not path.is_file():
        raise ValueError("SQLite snapshot does not exist")
    conn = sqlite3.connect(path.resolve().as_uri() + "?mode=ro", uri=True)
    conn.row_factory = sqlite3.Row
    try:
        routers = [dict(row) for row in conn.execute(
            "SELECT id, vendor, region, group_name AS 'group', role FROM routers ORDER BY id")]
        links = [dict(row) for row in conn.execute(
            "SELECT id, a, b, interface_a, interface_b, capacity_mbps, traffic_mbps, up FROM links ORDER BY id")]
        for link in links:
            if link["up"] not in (0, 1):
                raise ValueError("SQLite link up values must be 0 or 1")
            link["up"] = bool(link["up"])
        return {"routers": routers, "links": links}
    except sqlite3.Error as exc:
        raise ValueError("Invalid SQLite topology schema") from exc
    finally:
        conn.close()


def sniper_html(snapshot: dict, backend: str = "builtin") -> str:
    normalized = normalize(snapshot)
    payload = json.dumps({**normalized, "statistics": graph_statistics(normalized, backend)}, ensure_ascii=True)
    # A hostile string must not be able to close the embedded JSON script tag.
    payload = payload.replace("<", "\\u003c").replace(">", "\\u003e").replace("&", "\\u0026")
    return re.sub("__SNIPER_PAYLOAD__", lambda _: payload, TEMPLATE.read_text(encoding="utf-8"))


def write_sniper(snapshot: dict, output: Path, backend: str = "builtin") -> None:
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(sniper_html(snapshot, backend), encoding="utf-8")
