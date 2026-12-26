"""Optional explicit, read-only SSH collection with an injectable transport.

The demo never contacts a network. Real SSH requires an authorized lab inventory,
environment credentials and an installed optional dependency.
"""
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from getpass import getpass
import os
from typing import Callable, Protocol

from .models import Device

# Fixed, read-only examples. Validate command support against your lab platform.
COMMANDS = {"huawei": ("display version", "display interface brief"),
            "juniper": ("show version", "show interfaces terse"),
            "zte": ("show version", "show interface brief")}
DRIVERS = {"huawei": "huawei", "juniper": "juniper_junos", "zte": "zte_zxros"}


class Session(Protocol):
    def send_command(self, command: str, **kwargs: object) -> str: ...
    def disconnect(self) -> None: ...


@dataclass
class CollectionResult:
    device: str
    outputs: dict[str, str]
    error: str | None = None


def collect(devices: list[Device], connect: Callable[[Device], Session],
            workers: int = 4) -> list[CollectionResult]:
    """Bound concurrency and isolate device failures; always close sessions."""
    if not 1 <= workers <= 16:
        raise ValueError("workers must be between 1 and 16")

    def read(device: Device) -> CollectionResult:
        session = None
        outputs: dict[str, str] = {}
        try:
            session = connect(device)
            for command in COMMANDS[device.vendor]:
                outputs[command] = session.send_command(command, read_timeout=20)
            return CollectionResult(device.name, outputs)
        except Exception as exc:
            # Error details from SSH libraries can contain sensitive connection data.
            return CollectionResult(device.name, outputs, type(exc).__name__)
        finally:
            if session:
                try:
                    session.disconnect()
                except Exception:
                    pass

    with ThreadPoolExecutor(max_workers=workers) as pool:
        return list(pool.map(read, devices))


def ssh_connector() -> Callable[[Device], Session]:
    """Load credentials at runtime, require known SSH host keys."""
    try:
        from netmiko import ConnectHandler
    except ImportError as exc:
        raise RuntimeError("Install the optional ssh extra first") from exc
    username = os.environ.get("NETAUTO_USERNAME")
    if not username:
        raise ValueError("Set NETAUTO_USERNAME for your authorized lab account")
    password = os.environ.get("NETAUTO_PASSWORD") or getpass("Lab SSH password: ")

    def connect(device: Device) -> Session:
        return ConnectHandler(device_type=DRIVERS[device.vendor], host=device.address,
                              username=username, password=password, ssh_strict=True,
                              system_host_keys=True, conn_timeout=10,
                              auth_timeout=10, banner_timeout=15)
    return connect
