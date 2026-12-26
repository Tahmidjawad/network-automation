"""Normalized records shared by inventory, routing, optical and service audits."""
from dataclasses import dataclass
from ipaddress import ip_address
from typing import Any


@dataclass(frozen=True)
class Finding:
    """One actionable observation, independent of a device vendor."""

    severity: str
    domain: str
    device: str
    subject: str
    message: str


@dataclass(frozen=True)
class Device:
    name: str
    address: str
    vendor: str
    model: str
    serial: str
    version: str

    def __post_init__(self) -> None:
        ip_address(self.address)
        if self.vendor not in {"huawei", "juniper", "zte"}:
            raise ValueError(f"Unsupported vendor: {self.vendor}")
        if not self.name or not self.model:
            raise ValueError("Device name and model must not be empty")


def require_keys(row: dict[str, Any], *keys: str) -> None:
    """Fail early instead of silently turning absent fields into false findings."""
    if not isinstance(row, dict):
        raise ValueError("Expected a record object")
    missing = [key for key in keys if key not in row]
    if missing:
        raise ValueError(f"Missing field(s): {', '.join(missing)}")


def require_boolean(row: dict[str, Any], *keys: str) -> None:
    """Reject strings such as 'false', which Python would treat as true."""
    require_keys(row, *keys)
    for key in keys:
        if type(row[key]) is not bool:
            raise ValueError(f"{key} must be true or false")
