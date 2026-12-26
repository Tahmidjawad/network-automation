"""Render a self-contained, interactive HTML report with no web server."""
from collections import Counter
from dataclasses import asdict
from html import escape
import json
from pathlib import Path

from .audit import run_audit

# A static template keeps the dashboard independent of external libraries/CDNs.
_TEMPLATE = Path(__file__).with_name("dashboard_template.html")


def dashboard_html(snapshot: dict) -> str:
    findings, _ = run_audit(snapshot)
    counts = Counter(f.severity for f in findings)
    vendors = Counter(d["vendor"] for d in snapshot["devices"])
    down = sum(not link["up"] for link in snapshot["links"])
    data = {
        "findings": [asdict(f) for f in findings],
        "devices": [{"name": d["name"], "vendor": d["vendor"]} for d in snapshot["devices"]],
        "links": snapshot["links"],
        "vendors": dict(vendors),
    }
    # Prevent a literal script closing tag or markup in user-provided text.
    payload = json.dumps(data, ensure_ascii=True).replace("<", "\\u003c").replace(">", "\\u003e").replace("&", "\\u0026")
    domains = sorted({f.domain for f in findings})
    domain_options = "".join(f'<option value="{escape(d, quote=True)}">{escape(d.title())}</option>' for d in domains)
    replacements = {
        "__DEVICE_COUNT__": str(len(snapshot["devices"])),
        "__PORT_COUNT__": str(len(snapshot["ports"])),
        "__HIGH_COUNT__": str(counts["high"]),
        "__WARNING_COUNT__": str(counts["warning"]),
        "__DOWN_COUNT__": str(down),
        "__DOMAIN_OPTIONS__": domain_options,
        "__PAYLOAD__": payload,
    }
    html = _TEMPLATE.read_text(encoding="utf-8")
    # Replace placeholders in a single pass so user text cannot become a token.
    import re
    return re.sub("|".join(map(re.escape, replacements)), lambda m: replacements[m.group()], html)


def write_dashboard(snapshot: dict, output: Path) -> None:
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(dashboard_html(snapshot), encoding="utf-8")
