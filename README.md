# Network Automation & Operations Engineering

**Tahmid Jawad · Network Engineering · Python Automation · Multi-vendor IP/MPLS**

A practical portfolio of network operations workflows: turning device observations into structured inventories, routing and service audits, optical link analysis, configuration review plans, and actionable reports.

The modules are generalized educational implementations inspired by my professional network operations experience. All included devices, measurements, configuration samples and results are synthetic lab examples. They do not contain production credentials, customer information, or actual network records.

## Quick start — offline demo

Requires Python 3.10+; no third-party packages, network access or credentials are required for the audit.

```bash
git clone https://github.com/Tahmidjawad/network-automation.git
cd network-automation
python -m netauto audit examples/lab_snapshot.json
```

The example contains deliberately introduced failures. The audit identifies **6 high-severity findings and 10 warnings**, including a missing routing peer, a down NNI link, an optical threshold breach, and degraded L2VPN redundancy.

```text
HIGH    optics     lab-pe-02: uplink-1 — Rx -20 dBm outside [-18, -2] dBm
HIGH    routing    lab-pe-02: BGP:lab-pe-01 — Peer state: idle
WARNING capacity   lab-pe-01: uplink-1 — Utilization 85.0%
WARNING services   lab-pe-01: lab-vpn-100 — L2VPN redundancy degraded
```

The CLI creates three local reports:

- `reports/findings.csv` — prioritized operational findings, suitable for spreadsheet analysis.
- `reports/findings.sqlite3` — queryable findings database.
- `reports/route_summary.json` — per-device route counts by protocol.

## Portfolio projects

| Project | Demonstrated skills | Module |
|---|---|---|
| Device inventory & hardware | Multi-vendor records, hostname, serial, card/power status, duplicate IPs | [inventory.py](netauto/inventory.py), [parsers.py](netauto/parsers.py) |
| Route table & protocol assurance | IPv4/IPv6 prefix lookup, IGP/OSPF/IS-IS, BGP and LDP session baselines | [routing.py](netauto/routing.py) |
| IGP link quality | Metric baseline, latency and packet loss | [link_quality.py](netauto/link_quality.py) |
| NNI & topology analysis | LLDP-style link records, connectivity, single-link failure simulation | [topology.py](netauto/topology.py) |
| Optical monitoring | SFP diagnostics, received signal levels, estimated link-loss budget | [optics.py](netauto/optics.py) |
| Capacity & throughput | Port utilization and traffic-counter delta calculations | [inventory.py](netauto/inventory.py), [telemetry.py](netauto/telemetry.py) |
| MPLS service assurance | L2VPN path redundancy, LACP members, QoS policy and SLA baseline | [services.py](netauto/services.py) |
| Change engineering | Policy baseline, offline configuration diff, bandwidth and migration review/rollback plans | [configuration.py](netauto/configuration.py) |
| Parallel collection | Bounded read-only SSH, device-specific examples, isolated failures | [collector.py](netauto/collector.py) |
| Operations reporting | CSV, SQLite, route summary and terminal reporting | [storage.py](netauto/storage.py), [cli.py](netauto/cli.py) |

## Architecture

```mermaid
flowchart LR
    A[Synthetic lab snapshot] --> N[Normalized records]
    N --> I[Inventory and capacity]
    N --> R[Routing and topology]
    N --> O[Optical and service checks]
    I --> F[Prioritized findings]
    R --> F
    O --> F
    F --> C[CSV and SQLite]
    F --> T[CLI report]
    S[Optional authorized SSH] --> U[Local raw output]
    U -. manual normalization .-> N
```

The default workflow is entirely offline. Optional SSH collection writes raw outputs locally; automatic production-specific parsing is intentionally outside this lab's scope.

## More examples

```bash
# Longest-prefix match in the synthetic routing table
python -m netauto query examples/lab_snapshot.json lab-pe-01 203.0.113.66

# Vendor hostname extraction from an offline sample
python -m netauto hostname huawei examples/huawei_hostname.txt

# Structured route extraction
python -m netauto routes lab-pe-01 examples/normalized_routes.txt

# Compute Mbps from byte counters
python -m netauto throughput 0 1000000 2

# Generate a readable offline configuration diff
python -m netauto diff examples/baseline.txt examples/candidate.txt

# Produce a reviewable proposal and rollback values; never apply it
python -m netauto plan examples/change_proposal.json
```

## Optional authorized lab SSH

To try the limited read-only collector, use an authorized test environment, verify host keys, and install the optional dependency:

```bash
python -m venv .venv
# Activate the virtual environment for your platform.
python -m pip install -e ".[ssh]"
# Export NETAUTO_USERNAME; password is prompted if not set.
python -m netauto collect local/lab_inventory.json --authorized-lab
```

Use a private inventory containing the same device fields as the example snapshot's `devices` list. Validate vendor model/driver and read-only command support against your own lab. Never run against devices without permission. The collector does not send configuration commands or automatically feed the audit.

## Testing

```bash
python -m unittest discover -s tests -v
```

Tests validate the offline workflows, parsing, peer checks, topology resilience, API boundaries, counter resets, storage, and a mocked SSH transport. Real devices were not used for testing.

## Engineering notes

See [the workflow guide](docs/engineering-notes.md) for the problem-to-module mapping, data contracts, limitations, and design decisions.

The repository also retains earlier standalone scripts at the root for historical continuity. The documented `netauto` package is the supported portfolio entry point.

## Security and scope

- No live IP addresses, internal credentials, or company datasets are part of the new lab examples.
- Sample addresses use documentation ranges; report outputs and private inventories are excluded from Git.
- Credentials are loaded at runtime, never embedded in new source files.
- SSH requires known host keys and explicit authorization; configuration change planning is offline only.
- These examples demonstrate my engineering approach, rather than representing production code or measured production outcomes.

## Author

**Tahmid Jawad** — Network and systems engineering, Python automation, and IP/MPLS network operations.

[GitHub profile](https://github.com/Tahmidjawad)
