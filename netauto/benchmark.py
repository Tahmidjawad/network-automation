"""Measure the offline audit at a reproducible synthetic workload."""
from collections import Counter
import platform
from statistics import median
from time import perf_counter

from .audit import run_audit
from .synthetic import make_snapshot


def benchmark(devices: int = 9000, ports_per_device: int = 12,
              repeats: int = 3, seed: int = 42) -> dict:
    if not 1 <= repeats <= 10:
        raise ValueError("Use between 1 and 10 repetitions")
    start = perf_counter()
    snapshot = make_snapshot(devices, ports_per_device, seed, faults=True)
    generation = perf_counter() - start
    durations = []
    for _ in range(repeats):
        start = perf_counter()
        findings, _ = run_audit(snapshot)
        durations.append(perf_counter() - start)
    return {
        "data": "synthetic offline workload, not production measurements",
        "devices": len(snapshot["devices"]),
        "ports": len(snapshot["ports"]),
        "links": len(snapshot["links"]),
        "seed": seed,
        "repetitions": repeats,
        "python": platform.python_version(),
        "platform": platform.platform(),
        "generation_seconds": round(generation, 4),
        "audit_seconds": [round(x, 4) for x in durations],
        "median_audit_seconds": round(median(durations), 4),
        "findings": dict(Counter(f.severity for f in findings)),
    }


def benchmark_collection(devices: int = 48, workers: int = 8,
                         delay_seconds: float = .005) -> dict:
    """Compare sequential and parallel collection using a fake waiting transport.

    The wait models IO latency, not real SSH or measured router performance.
    No sockets are opened.
    """
    from time import sleep

    from .collector import collect
    from .inventory import load_devices

    if not 3 <= devices <= 500 or not 1 <= workers <= 16 or not 0 <= delay_seconds <= .1:
        raise ValueError("Invalid collection benchmark parameters")
    inventory = load_devices(make_snapshot(devices, 1)["devices"])

    class MockSession:
        def send_command(self, command: str, **kwargs: object) -> str:
            sleep(delay_seconds)
            return "synthetic read-only output"

        def disconnect(self) -> None:
            pass

    def timed(worker_count: int) -> tuple[float, int]:
        start = perf_counter()
        results = collect(inventory, lambda _: MockSession(), workers=worker_count)
        return perf_counter()-start, sum(r.error is not None for r in results)

    serial, first_failures = timed(1)
    parallel, second_failures = timed(workers)
    return {
        "data": "mock transport, not real SSH",
        "devices": devices,
        "workers": workers,
        "simulated_wait_per_command_seconds": delay_seconds,
        "serial_seconds": round(serial, 4),
        "parallel_seconds": round(parallel, 4),
        "observed_speedup": round(serial / parallel, 2) if parallel > 0 else None,
        "failed_collections": first_failures + second_failures,
    }
