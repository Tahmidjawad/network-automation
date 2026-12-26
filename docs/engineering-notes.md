# Engineering workflow guide

## Why this portfolio is modular

Network operations often involve many scripts for similar tasks: collecting state, parsing output, merging inventories, storing results and investigating incidents. A shared normalized data model avoids repeating the same logic across vendor-specific implementations.

The lab implementations are intentionally generalized. They demonstrate reusable concepts, not company-specific scripts or former-employer operational procedures.

## Workflow mapping

| Operational task | Generalized demonstration |
|---|---|
| Hostname and configuration extraction | Offline hostname patterns and configuration text diff |
| Hardware, chassis, line cards, power, serial and software inventory | Device and component records, duplicate identifier checks |
| Interface/port capacity and traffic policy | Utilization threshold, operational state and policy baseline |
| Optical transceiver/RSL monitoring | Receiver threshold and estimated link-loss checks |
| Routing table collection, route summary and subnet lookup | Normalized route parser, prefix aggregation counts, longest-prefix match |
| BGP, IGP and LDP checks | Expected-vs-observed peer audit; IGP metric and link-quality thresholds |
| LLDP, NNI and aggregation topology | Simplified undirected graph and simulated single-link failures |
| MPLS/L2VPN and LACP | Path status and minimum LAG member checks |
| Ping/latency/traffic observations | SLA thresholds and throughput counter deltas |
| Aggregation shifting, bandwidth upgrades, configuration review | Normalized VLAN/VPN/AAA policy baseline, non-executable proposals, field-level rollback and local diffs |
| Data extraction and database reporting | Parameterized SQLite inserts, CSV and route summary JSON |
| Network information assistant or dashboard | Local CLI queries and prioritized report output |
| Multi-vendor automation | Injectable, parallel read-only SSH collector with explicit lab opt-in |

## Data flow

1. Collect authorized read-only device output, or start with an offline lab snapshot.
2. Normalize vendor-specific observations into the JSON schema demonstrated in the sample.
3. Validate identifiers and thresholds.
4. Compare observed state with expected-state baselines.
5. Produce machine-readable and human-readable findings.
6. For a proposed change, separately prepare a review/rollback document; do not apply it from these examples.

## Data contract

Use the [sample snapshot](../examples/lab_snapshot.json) as the exact field reference.

- Devices: unique name, management address, vendor, model, serial, software version.
- Ports: parent device, interface name, administrative/operational state, capacity and observed traffic in Mbps, optional interface address/prefix.
- Hardware: parent device, component slot and normalized status.
- Routes: device, protocol, prefix and next hop.
- Peers: device, peer, protocol and normalized observed state; expected peers are supplied separately.
- Optical readings: device, interface, RX reading and receiver limits in dBm; optional peer TX and permitted loss in dB.
- Links: endpoints and operational state; multiple links between two nodes are allowed.
- Services: circuits with primary and backup status; bundles with active and minimum member count; policy expected/configured rates; latency/loss probes with thresholds.

Inputs are synthetic; malformed key fields fail early. The lab does not have a full schema enforcement or discovery layer.

## Practical design tradeoffs

- **Offline first:** no connectivity requirement and safe CI execution.
- **No embedded secrets:** credentials are supplied at runtime through local environment or an interactive prompt.
- **Deterministic audits:** thresholds and expectations are explicit input rather than hidden assumptions.
- **Concurrency control:** the SSH collector has a worker limit and isolates failed devices.
- **Data safety:** the collector reports only error class names; raw output can itself be confidential and should stay private.
- **SQLite reporting:** a simple local store; a production system would use report IDs, schema migrations and retention policies.
- **Resilience:** single-link failures are simulated by recomputing connectivity, suitable for small examples; use a linear-time bridge algorithm for large-scale topologies.
- **Optical interpretation:** estimated loss assumes compatible peer TX and local RX measurements taken at an appropriate time; it does not replace calibrated measurements.
- **Change review:** rollback values and verification steps are descriptive; platform-specific syntax, approvals, maintenance windows and execution are deliberately excluded.

## Validation

The automated test suite runs against synthetic snapshots and fake sessions. It does not claim interoperability with every vendor OS release or live-network deployment. This is a portable demonstration, not production-ready network management software.
