"""Optional explicit, read-only SSH collection with an injectable transport.

The demo never contacts a network. Real SSH requires an authorized lab inventory,
environment credentials and an installed optional dependency.
"""
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from getpass import getpass
import logging
import os
from time import perf_counter, sleep
from typing import Callable, Protocol

from .models import Device

LOG = logging.getLogger(__name__)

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
    attempts: int = 1
    duration_seconds: float = 0.0


def collect(devices: list[Device], connect: Callable[[Device], Session],
            workers: int = 4, retries: int = 0, backoff_seconds: float = 0.5) -> list[CollectionResult]:
    """Bound concurrency, retry transient failures and always close sessions.

    Authentication and unclassified errors are not retried. Logs omit device
    addresses, credentials and raw exception text.
    """
    if not 1 <= workers <= 16:
        raise ValueError("workers must be between 1 and 16")
    if not 0 <= retries <= 3 or not 0 <= backoff_seconds <= 10:
        raise ValueError("Use 0 to 3 retries and 0 to 10 seconds of backoff")

    def read(device: Device) -> CollectionResult:
        start = perf_counter()
        for attempt in range(1, retries + 2):
            session = None
            outputs: dict[str, str] = {}
            retry = False
            try:
                session = connect(device)
                for command in COMMANDS[device.vendor]:
                    outputs[command] = session.send_command(command, read_timeout=20)
                return CollectionResult(device.name, outputs, attempts=attempt,
                                        duration_seconds=round(perf_counter()-start, 4))
            except Exception as exc:
                error = type(exc).__name__
                retry = isinstance(exc, (TimeoutError, ConnectionError)) and attempt <= retries
                LOG.info("Collection attempt %d failed (%s), retry=%s", attempt, error, retry)
                if not retry:
                    return CollectionResult(device.name, outputs, error, attempt,
                                            round(perf_counter()-start, 4))
            finally:
                if session:
                    try:
                        session.disconnect()
                    except Exception:
                        LOG.warning("SSH session cleanup failed")
            if retry:
                sleep(backoff_seconds * 2 ** (attempt-1))
        raise RuntimeError("Collection loop completed unexpectedly")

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
