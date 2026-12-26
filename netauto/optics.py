"""SFP/DOM received signal level (RSL), link budget and hardware alarms."""
from math import isfinite
from .models import Finding, require_keys


def audit_optics(readings: list[dict]) -> list[Finding]:
    """Compare measurements with per-transceiver thresholds, not universal limits."""
    findings = []
    for row in readings:
        require_keys(row, "device", "interface", "rx_dbm", "low_dbm", "high_dbm")
        rx, low, high = map(float, (row["rx_dbm"], row["low_dbm"], row["high_dbm"]))
        if not all(map(isfinite, (rx, low, high))) or low >= high:
            raise ValueError("Optical thresholds must be finite and low < high")
        if not low <= rx <= high:
            findings.append(Finding("high", "optics", row["device"], row["interface"],
                                    f"Rx {rx:g} dBm outside [{low:g}, {high:g}] dBm"))
        if row.get("peer_tx_dbm") is not None and row.get("max_loss_db") is not None:
            tx, max_loss = float(row["peer_tx_dbm"]), float(row["max_loss_db"])
            if not all(map(isfinite, (tx, max_loss))) or max_loss < 0:
                raise ValueError("Invalid transmit power or loss budget")
            loss = tx - rx
            if loss > max_loss:
                findings.append(Finding("warning", "optics", row["device"], row["interface"],
                                        f"Estimated link loss {loss:.2f} dB exceeds {max_loss:g} dB budget"))
    return findings
