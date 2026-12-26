# Network Automation

[![Tests](https://github.com/Tahmidjawad/network-automation/actions/workflows/ci.yml/badge.svg)](https://github.com/Tahmidjawad/network-automation/actions/workflows/ci.yml)

Hi, I'm Tahmid Jawad. I built this portfolio to share some of the network engineering and automation techniques I have used in my work. My experience includes multi-vendor IP/MPLS networks, troubleshooting, Python scripting and network operations.

I wanted to make these examples easy to run and understand, even without physical routers. The data and configurations are fictional lab examples, not copies of my former employer's network or production code.

## Explore the portfolio

- [SNIPER topology and utilization analyzer](docs/sniper.md): interactive router map with group and region filters and failure simulation.
- [Incident case studies](docs/case-studies.md): aggregation migration, IGP quality, BGP and MPLS L2VPN.
- [Interactive dashboard](docs/dashboard-demo.html): download the HTML file and open it locally, or generate it with the command below.
- [Scaling benchmark](docs/benchmark.md): an offline audit of 9,000 synthetic devices and 108,000 interfaces.
- [Lab integration guide](docs/lab-guide.md): how to validate the read-only collector in an authorized virtual lab.

## Projects

| Project | What it does |
|---|---|
| [Network inventory](netauto/inventory.py) | Checks hostnames, hardware, software versions, serial numbers, IP addresses and port utilization. |
| [Routing analysis](netauto/routing.py) | Summarizes routing tables, finds the best matching prefix and checks OSPF, IS-IS, BGP and LDP peers. |
| [IGP link quality](netauto/link_quality.py) | Checks routing metrics, latency and packet loss. |
| [Topology analysis](netauto/topology.py) | Identifies disconnected devices and links without an alternate path. |
| [SNIPER](docs/sniper.md) | Visualizes link utilization with color-coded connections, regional filters and an optional NetworkX backend. |
| [Optical monitoring](netauto/optics.py) | Compares SFP receive power with optical thresholds and estimated link loss. |
| [Service assurance](netauto/services.py) | Checks MPLS L2VPN redundancy, LACP, QoS and SLA measurements. |
| [Throughput](netauto/telemetry.py) | Calculates traffic rates from byte counters. |
| [Configuration review](netauto/configuration.py) | Compares configurations and prepares a change and rollback plan for review. |
| [Device collection](netauto/collector.py) | Collects read-only output from authorized Huawei, Juniper and ZTE lab devices. |
| [Reporting](netauto/storage.py) | Stores findings and normalized routes in SQLite and exports CSV reports. |
| [Dashboard](netauto/dashboard.py) | Creates an interactive local report with topology, severity filters and search. |
| [Benchmarks](netauto/benchmark.py) | Measures audit scale and mock collection concurrency. |

## Run the demo

You only need Python 3.10 or later. No router, SSH account or additional Python package is required for the offline demo.

```bash
git clone https://github.com/Tahmidjawad/network-automation.git
cd network-automation
python -m netauto audit examples/lab_snapshot.json
```

The sample includes several intentionally introduced faults. Here is part of the output:

```text
HIGH    optics     lab-pe-02: uplink-1 | Rx -20 dBm outside [-18, -2] dBm
HIGH    routing    lab-pe-02: BGP:lab-pe-01 | Peer state: idle
WARNING capacity   lab-pe-01: uplink-1 | Utilization 85.0%
WARNING services   lab-pe-01: lab-vpn-100 | L2VPN redundancy degraded
```

The demo finds 6 high severity issues and 10 warnings. It also creates three local reports.

- `reports/findings.csv`: findings for spreadsheet review
- `reports/findings.sqlite3`: findings and normalized routing table
- `reports/route_summary.json`: route counts by device and protocol

## SNIPER network visualization

```bash
python -m netauto sniper examples/sniper_topology.json
```

Open the generated `reports/sniper.html`. The fictional topology demonstrates red overloaded links, region and group filters, interface inspection, and link failure simulation. You can also open the [live SNIPER demo](https://tahmidjawad.github.io/sniper/) or download the [standalone HTML file](docs/sniper-demo.html).

See the [SNIPER guide](docs/sniper.md) for the optional NetworkX and SQLite workflows.

## Interactive dashboard

```bash
python -m netauto dashboard examples/lab_snapshot.json
```

Open `reports/dashboard.html` in your browser. The report shows a snapshot of device counts, interface counts, link status, a topology diagram and filterable findings. It is an offline report rather than a live monitoring platform.

## Case studies and benchmark

```bash
python -m netauto scenario aggregation
python -m netauto scenario igp
python -m netauto scenario bgp
python -m netauto scenario l2vpn
python -m netauto benchmark --devices 9000 --ports-per-device 12 --repeats 3
python -m netauto benchmark-collection --devices 48 --workers 8
```

I measured a median audit time of 5.26 seconds for 9,000 fictional devices and 108,000 interfaces in the development environment. The result excludes network collection and report output. The [benchmark notes](docs/benchmark.md) describe the test conditions and individual trials.

## How it works

```mermaid
flowchart LR
    A[Lab snapshot] --> N[Normalized records]
    N --> I[Inventory and capacity]
    N --> R[Routing and topology]
    N --> O[Optical and service checks]
    I --> F[Findings]
    R --> F
    O --> F
    F --> C[CSV and SQLite]
    F --> T[CLI and dashboard]
    S[Optional authorized SSH] --> U[Local output]
    U -. manual normalization .-> N
```

I use a common set of records to keep the audit logic separate from vendor-specific collection and parsing. This makes the individual checks easier to test and reuse.

## Other examples

```bash
# Find a matching route
python -m netauto query examples/lab_snapshot.json lab-pe-01 203.0.113.66

# Extract a hostname
python -m netauto hostname huawei examples/huawei_hostname.txt

# Parse normalized route text
python -m netauto routes lab-pe-01 examples/normalized_routes.txt

# Calculate throughput in Mbps
python -m netauto throughput 0 1000000 2

# Compare two offline configurations
python -m netauto diff examples/baseline.txt examples/candidate.txt

# Prepare a change proposal for review
python -m netauto plan examples/change_proposal.json
```

## Optional SSH collection

The collector is separate from the offline audit. It requires an authorized lab, trusted SSH host keys and the optional Netmiko dependency.

```bash
python -m venv .venv
# Activate the virtual environment for your platform.
python -m pip install -e ".[ssh]"
# Set NETAUTO_USERNAME in your shell. The password can be entered at runtime.
python -m netauto collect local/lab_inventory.json --authorized-lab --workers 2 --retries 1
```

Keep your lab inventory in the ignored `local/` directory, using the device fields in [lab_snapshot.json](examples/lab_snapshot.json). The collector saves raw output locally for manual normalization. The device commands are read-only examples and may need to be adapted for a particular model or software version.

## Testing

```bash
python -m unittest discover -s tests -v
# Optional JavaScript interaction tests (Node.js 18+)
node --test tests/dashboard_ui.test.cjs tests/sniper_ui.test.cjs
```

The tests use synthetic data, mock SSH sessions and a small DOM double for dashboard interactions. They do not connect to live networks.

Read the [engineering notes](docs/engineering-notes.md) for the data format, design choices and current limitations.

## Security

The example device and interface IP addresses use documentation ranges. No production credentials, customer records or internal configurations are included. Keep your own data and credentials private. Configuration proposals do not make changes on a router.

## About me

**Tahmid Jawad**

Network engineering, network operations and Python automation.

[GitHub profile](https://github.com/Tahmidjawad)
