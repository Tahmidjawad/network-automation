# Scaling the offline audit

A network automation tool needs to handle large inventories without making each additional device disproportionately expensive to process. I used a deterministic synthetic workload to measure the current audit implementation.

## Offline audit

```bash
python -m netauto benchmark --devices 9000 --ports-per-device 12 --repeats 3
```

The command creates 9,000 fictional devices, 108,000 port records and 9,000 links. All addresses use the IPv6 documentation prefix. The generator injects a controlled mixture of optical, routing, service, metric, capacity and link faults.

| Measured example | Result |
|---|---:|
| Synthetic devices | 9,000 |
| Port records | 108,000 |
| Links | 9,000 |
| Generation time | 2.2944 s |
| Audit run 1 | 6.9626 s |
| Audit run 2 | 5.2625 s |
| Audit run 3 | 2.8265 s |
| Median audit time | 5.2625 s |
| High severity findings | 187 |
| Warnings | 9,371 |

Measured in the development environment using Python 3.12.16 on Linux. Times vary with machine load and hardware. Generation is timed separately, and the audit timing does not include SSH, report serialization or disk writes.

Many warnings are expected from the intentionally broken ring topology. A ring with one link down has no alternate path, so each remaining link is a bridge. This is a useful stress test, not a representative alarm rate for a production network.

### Why the graph algorithm matters

Instead of removing each link and repeating a traversal, the [topology module](../netauto/topology.py) finds bridge edges using discovery times and low-link values. The traversal is linear in the graph size, apart from sorting nodes for deterministic ordering. It also handles parallel links and uses an explicit stack to avoid recursion depth failures.

Tests compare the result with a brute-force reference on small random graphs and check a 2,500-node chain.

## Mock collection benchmark

```bash
python -m netauto benchmark-collection --devices 48 --workers 8
```

The fake SSH transport waits 5 ms for each read-only command. No sockets or real network connections are used.

| Measured example | Result |
|---|---:|
| Devices | 48 |
| Sequential collection | 0.5603 s |
| Parallel collection (8 workers) | 0.0760 s |
| Observed speedup | 7.37x |
| Collection failures | 0 |

This demonstrates why bounded concurrency is useful for I/O-heavy workloads. It is not a measurement of router throughput or real SSH performance.

The [collector](../netauto/collector.py) limits worker count, retries selected transient timeout/connection errors, closes sessions and reports error types instead of raw exception details. Actual SSH capacity and rate limits must be validated in the authorized lab before deployments.
