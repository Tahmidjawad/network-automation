# Network engineering case studies

These exercises are inspired by common problems I encountered in telecom network operations. I built fictional snapshots to demonstrate the reasoning and automation workflow without disclosing company configurations or customer records.

Each exercise starts with an incident snapshot and compares it with a healthy reference. The reported counts refer to the fictional exercise, not the outcome of an actual production change.

## 1. Aggregation migration and redundancy

**Problem.** During an aggregation migration, taking a link out of service can leave the network connected but without an alternate path. Merely checking reachability is not enough.

**Approach.** Build a topology from the link inventory, simulate the unavailable link, identify the remaining bridge links and check interface state. After a proposed migration, compare the observed state with the planned healthy state.

```mermaid
flowchart LR
    A[Aggregation A] --- B[Aggregation B]
    B --- C[Core A]
    C --- D[Core B]
    D --- E[Aggregation C]
    E --- F[Aggregation D]
    F --- A
    linkStyle 0 stroke:#cf5555,stroke-width:3px,stroke-dasharray:6
```

The dashed connection represents the simulated unavailable link. The remaining links are single points of failure in this small example.

```bash
python -m netauto scenario aggregation
```

The exercise reports seven findings in the incident snapshot: one down interface, one down NNI link and five bridge links. The healthy reference has no findings.

**Engineering takeaway.** A change plan should verify both connectivity and resilience, include rollback criteria and avoid making unreviewed changes.

## 2. IGP link quality and metric consistency

**Problem.** An IGP adjacency may still be up while a path suffers packet loss, high latency or an unintended routing metric.

**Approach.** Compare performance observations and the configured metric with explicit engineering thresholds. Keep the severity based on the type of deviation.

```bash
python -m netauto scenario igp
```

The synthetic case introduces metric drift, excessive latency and packet loss. It produces three findings before recovery and none in the healthy reference.

**Engineering takeaway.** Protocol status alone is not a sufficient link health indicator. Compare both control-plane state and data-plane observations.

## 3. BGP baseline audit

**Problem.** A peer can be idle, missing or unexpected compared with the approved routing design.

**Approach.** Normalize peer records into device, peer, protocol and state. Compare observed BGP sessions with the expected baseline and investigate differences before making a configuration change.

```bash
python -m netauto scenario bgp
```

The fictional peer is idle. One finding is reported; the restored reference has none.

**Engineering takeaway.** Baseline comparison is a safer first step than automatically removing a peer. This exercise does not delete configurations or change routing policy.

## 4. MPLS L2VPN and LACP redundancy

**Problem.** A customer-facing circuit may remain available through its primary path while the backup is down. A LAG can also fall below its required membership.

**Approach.** Model the primary and backup path separately, then check active bundle membership against a stated minimum.

```mermaid
flowchart LR
    C1[Lab CE] --> PE1[Lab PE 1]
    PE1 --> P1[Primary path]
    PE1 -.-> P2[Backup path]
    P1 --> PE2[Lab PE 2]
    P2 -.-> PE2
    PE2 --> C2[Lab CE]
```

```bash
python -m netauto scenario l2vpn
```

Two findings are generated for the deliberately degraded service and bundle. The healthy reference clears both.

**Engineering takeaway.** Monitor service redundancy as well as availability. Treat backup-path failure as actionable even when traffic still flows.

## Reproducing the results

The [scenario module](../netauto/scenarios.py) builds both snapshots from the deterministic [synthetic generator](../netauto/synthetic.py). The scenario command reports resolved, introduced and remaining findings. None of the exercises accesses a device or applies a change.
