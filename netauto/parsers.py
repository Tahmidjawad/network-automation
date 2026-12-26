"""Small, testable extraction examples for offline multivendor text snapshots.

Patterns cover the documented synthetic fixtures only. Production CLI formats
vary by platform and version, so unknown lines are deliberately not guessed.
"""
import re
from ipaddress import ip_network


def extract_hostname(text: str, vendor: str) -> str:
    patterns = {
        "huawei": r"(?m)^\s*sysname\s+(\S+)\s*$",
        "juniper": r"(?m)^\s*(?:set system )?host-name\s+([^;\s]+)\s*;?\s*$",
        "zte": r"(?m)^\s*hostname\s+(\S+)\s*$",
    }
    if vendor not in patterns:
        raise ValueError(f"Unknown vendor: {vendor}")
    matches = set(re.findall(patterns[vendor], text))
    if len(matches) != 1:
        raise ValueError("Expected exactly one hostname in the offline snapshot")
    return matches.pop()


def extract_routes(text: str, device: str) -> list[dict]:
    """Parse documented normalized lines: PROTOCOL PREFIX NEXT_HOP.

    This is an interchange format after a vendor-specific extraction stage,
    not a general parser for arbitrary router output.
    """
    routes = []
    for line_no, line in enumerate(text.splitlines(), start=1):
        content = line.strip()
        if not content or content.startswith("#"):
            continue
        fields = content.split()
        if len(fields) != 3:
            raise ValueError(f"Line {line_no}: expected three route fields")
        protocol, prefix, next_hop = fields
        from ipaddress import ip_address
        routes.append({"device": device, "protocol": protocol.upper(),
                       "prefix": str(ip_network(prefix, strict=False)),
                       "next_hop": str(ip_address(next_hop))})
    return routes
