"""Convert counter deltas to throughput without mistaking resets for traffic."""
from math import isfinite


def throughput_mbps(before_bytes: int, after_bytes: int, seconds: float) -> float | None:
    """Return Mbps, or None for a reset/wrap that cannot be resolved confidently."""
    if not isfinite(seconds) or seconds <= 0 or min(before_bytes, after_bytes) < 0:
        raise ValueError("Counter values must be nonnegative and interval positive")
    if after_bytes < before_bytes:
        return None
    return (after_bytes - before_bytes) * 8 / seconds / 1_000_000
