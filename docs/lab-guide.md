# Lab integration

The default portfolio examples are offline. I have not connected the repository to physical routers or a running GNS3 or EVE-NG lab.

## Offline lab

Use the included fixtures to run the audit, compare incident scenarios and explore an interactive report.

```bash
python -m netauto generate --devices 12 --ports-per-device 12 --faults
python -m netauto audit reports/synthetic.json
python -m netauto dashboard reports/synthetic.json
python -m netauto scenario igp
```

Open `reports/dashboard.html` in a browser. It works without a web server or external libraries.

## Optional virtual router lab

A suitable next step is a small, isolated virtual network in GNS3, EVE-NG, or another emulator. Use only router images you have permission to use and follow the emulator's instructions.

Recommended conceptual topology:

```mermaid
flowchart LR
    A[Automation host] --- M[Isolated lab management network]
    M --- PE1[PE 1]
    M --- PE2[PE 2]
    M --- P[Transit router]
    PE1 --- P
    P --- PE2
```

1. Build the lab with a separate management network and no connection to a production environment.
2. Configure a read-only SSH account in each lab device and verify its SSH host key.
3. Save a private JSON inventory under the ignored `local/` directory. It must be an array using the device fields in [lab_snapshot.json](../examples/lab_snapshot.json).
4. Install the optional collector dependency in a virtual environment and set the username in your shell.
5. Collect initial state using the authorized lab flag.

```bash
python -m pip install -e ".[ssh]"
python -m netauto collect local/lab_inventory.json --authorized-lab --workers 2 --retries 1
```

The collector prompts for a password if it is not supplied in the environment. Keep captured output in the ignored reports directory. It contains actual lab state and may include sensitive information.

## Validation checklist

- Confirm SSH host-key verification and read-only access.
- Check command compatibility with each vendor and software version.
- Inspect collected output and normalize it into the documented JSON fields.
- Run the offline audit against the normalized snapshot.
- Record baseline and altered lab state, then compare the results.
- Restore the isolated lab to its intended state.

The provided collector does not configure routers or automatically normalize every vendor CLI format. The included automated tests use fake sessions. A live lab run remains a separate validation step.
