"""Review configuration snapshots and create non-executable change proposals."""
from dataclasses import asdict, dataclass
from difflib import unified_diff


def configuration_diff(before: str, after: str) -> str:
    """Produce a readable diff; do not connect to a device or apply changes."""
    return "".join(unified_diff(before.splitlines(keepends=True),
                                after.splitlines(keepends=True),
                                fromfile="baseline", tofile="candidate"))


@dataclass(frozen=True)
class ChangeProposal:
    device: str
    objective: str
    before: dict
    proposed: dict


def review_plan(proposal: ChangeProposal) -> dict:
    """Create an approval checklist and field-level rollback plan.

    The output is descriptive, not device commands; change execution is excluded.
    """
    fields = sorted(set(proposal.before) | set(proposal.proposed))
    changes = {key: {"before": proposal.before.get(key), "after": proposal.proposed.get(key)}
               for key in fields if proposal.before.get(key) != proposal.proposed.get(key)}
    return {"proposal": asdict(proposal), "changes": changes,
            "rollback": {key: value["before"] for key, value in changes.items()},
            "checks": ["Review intended service impact", "Verify current state and backup",
                       "Obtain explicit change approval", "Validate in a lab",
                       "Monitor service after approved change"],
            "execution_enabled": False}


def audit_baselines(records: list[dict]) -> list:
    """Compare normalized configuration policy fields, not private raw config.

    Examples include expected VLAN, VPN instance or AAA policy presence.
    The input is a list of factual observed and approved expected values.
    """
    from .models import Finding, require_keys
    findings = []
    for row in records:
        require_keys(row, "device", "subject", "expected", "observed")
        if row["observed"] != row["expected"]:
            findings.append(Finding("warning", "configuration", row["device"], row["subject"],
                                    "Normalized policy differs from approved baseline"))
    return findings
