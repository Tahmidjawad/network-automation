# SNIPER: Network topology and link utilization analyzer

I developed SNIPER-style tools in my network operations work to visualize router connectivity and link utilization by group and region. This independent lab implementation recreates the general engineering workflow using fictional routers and measurements, without copying proprietary implementations or network records.

## Run the demo

```bash
python -m netauto sniper examples/sniper_topology.json
```

Open `reports/sniper.html` in your browser. Alternatively, download the [ready-made HTML demonstration](sniper-demo.html) and open it directly. No network connection or web server is required.

You can also explore the [live SNIPER portfolio demo](https://tahmidjawad.github.io/sniper/).

The sample has 12 routers across two fictional regions and a shared core, with 21 links.

| Link classification | Demo count |
|---|---:|
| Normal, up to 50% utilization | 10 |
| Elevated, above 50% through 80% | 5 |
| High, above 80% | 4 |
| No measurement | 1 |
| Down | 1 |

A link uses the ratio of observed traffic in Mbps to capacity in Mbps. The colors distinguish congestion from link availability. Green means utilization up to 50%, amber means above 50% and up to 80%, red means above 80%, gray dashed means down, and purple dashed means a simulated failure. Missing measurements are unknown, not zero.

## What to explore

- Filter by region, router group, utilization band, or router/link name. Enable neighboring routers to see the connections into the selected scope.
- Select an individual router or link on the region-separated graph. Router cards also display their vendor. The inspector shows router role, region and vendor, or link endpoints, interfaces, observed traffic, capacity and utilization.
- Select link-14 and click **Simulate selected link failure**. The access router loses its only active connection, increasing the number of connected components from one to two.
- Reset the simulation to restore the baseline. No real device is contacted or changed.

The resilience counts always refer to the whole network, not the filtered view. The observed traffic values are kept unchanged by the graph simulation. The viewer does not predict traffic rerouting, convergence, future utilization or service impact.

## Graph analysis

The default implementation uses the same iterative bridge algorithm as the main network audit. It handles parallel physical links and distinguishes a disconnected topology from a connected network with single points of failure.

The original technique also used NetworkX to represent relational link data as a graph. To demonstrate that workflow, the lab includes an optional NetworkX MultiGraph backend:

```bash
python -m pip install -e ".[graph]"
python -m netauto sniper examples/sniper_topology.json --backend networkx
```

The optional backend computes connected components and bridge links from a multigraph. A simple-graph bridge only counts as a physical bridge if it has exactly one active parallel edge. Both backends are intended to produce the same graph metrics.

## Data preparation

The [JSON fixture](../examples/sniper_topology.json) illustrates the expected schema. Each router contains its ID, vendor, region, group and role. Optional normalized x and y coordinates control the visual layout. Each link has a unique ID, endpoints, interface names, capacity, optional traffic measurement and operational state.

The interactive viewer is intended for focused views of up to 150 routers and 600 links. For larger inventories, use the whole-network audit and select the relevant groups or regions before generating the interactive snapshot.

### Optional SQLite extraction

SNIPER can read an existing local database with the following logical schema. The source database is opened read-only.

```sql
CREATE TABLE routers (
  id TEXT PRIMARY KEY,
  vendor TEXT NOT NULL,
  region TEXT NOT NULL,
  group_name TEXT NOT NULL,
  role TEXT NOT NULL
);
CREATE TABLE links (
  id TEXT PRIMARY KEY,
  a TEXT NOT NULL,
  b TEXT NOT NULL,
  interface_a TEXT NOT NULL,
  interface_b TEXT NOT NULL,
  capacity_mbps REAL NOT NULL,
  traffic_mbps REAL,
  up INTEGER NOT NULL CHECK (up IN (0, 1))
);
```

After populating it with authorized lab records:

```bash
python -m netauto sniper local/lab_topology.sqlite3 --sqlite
```

Keep your private database and generated reports in ignored local directories. The HTML report embeds all supplied router and link data, so only share reports built from authorized, nonconfidential snapshots.

## Validation

Tests cover utilization boundaries, invalid records, failure analysis, SQLite extraction, HTML data escaping, region filters and interaction through a JavaScript DOM double. The NetworkX parity test runs when the optional dependency is installed. No real network is accessed.
