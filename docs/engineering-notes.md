# Engineering notes

## Why I organized the code this way

In network operations, many tasks follow the same pattern. We collect information, extract useful fields, compare the information against an expected state, and create a report. Keeping these steps separate makes it easier to maintain the code when working with equipment from different vendors.

This repository contains simplified examples of those workflows. It is not a production network management system.

## From collection to reporting

1. Start with the fictional lab snapshot or read-only output from an authorized lab device.
2. Convert device output into a common JSON structure.
3. Check measurements and observed configuration against the expected values.
4. Sort findings by severity and export a report.
5. Where a change is needed, prepare a proposal, verification steps and rollback values for review.

The SSH collector and configuration review tools do not change devices. Automatic parsing of arbitrary vendor output is outside the current scope.

## Data format

The [sample snapshot](../examples/lab_snapshot.json) shows all fields used by the audit.

| Record | Fields and purpose |
|---|---|
| Devices | Name, management address, vendor, model, serial and software version |
| Ports | Device, interface, administrative and operational state, capacity and traffic in Mbps, optional interface IP |
| Hardware | Device, slot and component status |
| Routes | Device, protocol, prefix and next hop |
| Peers | Observed protocol state and separate expected peer records |
| Optical readings | RX power and receiver limits in dBm, optional peer TX and permitted loss in dB |
| Links | Network endpoints and operational state |
| Circuits and bundles | L2VPN path state and LACP membership |
| Policies and probes | Expected rate, configured rate, packet loss and latency thresholds |
| Link quality | IGP metric baseline and performance observations |
| Configuration baselines | Expected and observed normalized policy values |

The audit checks for missing records, invalid field values and unknown device references. It does not provide a complete schema or automatic discovery.

## Design choices

- **Offline testing:** The whole audit can run with just Python and the example files.
- **Expected state:** Thresholds and expected peers are provided in the snapshot instead of being hardcoded to one network.
- **Collection:** A small thread pool limits simultaneous SSH connections. Selected transient failures can be retried with backoff; a failure on one device does not stop the rest.
- **Storage:** SQLite makes it easy to inspect the findings and routing entries without setting up a database server.
- **Topology:** The bridge algorithm uses discovery times and low-link values with an explicit stack. It avoids repeated traversals and handles parallel links.
- **Optical checks:** The loss calculation assumes appropriate, compatible transmit and receive measurements. The limits are specific to the transceiver.
- **Change review:** A proposal contains before and after values, including rollback information. Actual changes require separate platform-specific procedures and approval.

## Current limitations

The SSH tests use mock sessions. The collector has not been validated on every supported device model or OS version. The hostname parser supports the included text examples, and the route parser expects a normalized text format. Deployment, access control, monitoring schedules, credential management and long-term report retention would need additional work for production.
