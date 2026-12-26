"""IGP link quality: compare directional metric and latency/loss observations."""
from math import isfinite

from .models import Finding, require_keys


def audit_link_quality(samples: list[dict]) -> list[Finding]:
    """Evaluate explicit per-link engineering thresholds and metric baselines."""
    result = []
    for row in samples:
        require_keys(row, "device", "link", "configured_metric", "expected_metric",
                     "latency_ms", "loss_pct", "latency_limit_ms", "loss_limit_pct")
        latency, loss, max_latency, max_loss = map(float, (
            row["latency_ms"], row["loss_pct"], row["latency_limit_ms"], row["loss_limit_pct"]))
        if (not all(map(isfinite, (latency, loss, max_latency, max_loss))) or min(latency, max_latency) < 0
                or not 0 <= loss <= 100 or not 0 <= max_loss <= 100):
            raise ValueError("Invalid link quality measurements or thresholds")
        if min(row["configured_metric"], row["expected_metric"]) < 0:
            raise ValueError("IGP metrics must not be negative")
        if row["configured_metric"] != row["expected_metric"]:
            result.append(Finding("warning", "link-quality", row["device"], row["link"],
                                  "IGP metric differs from expected baseline"))
        if latency > max_latency:
            result.append(Finding("warning", "link-quality", row["device"], row["link"],
                                  f"Latency {latency:g} ms exceeds {max_latency:g} ms"))
        if loss > max_loss:
            result.append(Finding("high", "link-quality", row["device"], row["link"],
                                  f"Packet loss {loss:g}% exceeds {max_loss:g}%"))
    return result
