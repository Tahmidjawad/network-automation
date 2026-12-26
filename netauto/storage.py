"""Save audit results and normalized routes for local reporting."""
from dataclasses import asdict
from ipaddress import ip_address, ip_network
from pathlib import Path
import csv
import sqlite3

from .models import Finding, require_keys


def save_findings(database: Path, findings: list[Finding],
                  routes: list[dict] | None = None) -> None:
    """Replace the current report in a transaction; keep unrelated tables intact."""
    route_rows = []
    if routes is not None:
        for route in routes:
            require_keys(route, "device", "protocol", "prefix", "next_hop")
            route_rows.append((route["device"], route["protocol"].upper(),
                               str(ip_network(route["prefix"], strict=False)),
                               str(ip_address(route["next_hop"]))))
    db = sqlite3.connect(database)
    try:
        with db:
            db.execute("""
                CREATE TABLE IF NOT EXISTS findings (
                    severity TEXT, domain TEXT, device TEXT, subject TEXT, message TEXT
                )
            """)
            db.execute("DELETE FROM findings")
            db.executemany("INSERT INTO findings VALUES (?, ?, ?, ?, ?)",
                           [(f.severity, f.domain, f.device, f.subject, f.message)
                            for f in findings])
            if routes is not None:
                db.execute("""
                    CREATE TABLE IF NOT EXISTS routes (
                        device TEXT, protocol TEXT, prefix TEXT, next_hop TEXT
                    )
                """)
                db.execute("DELETE FROM routes")
                db.executemany("INSERT INTO routes VALUES (?, ?, ?, ?)", route_rows)
    finally:
        db.close()


def export_csv(path: Path, findings: list[Finding]) -> None:
    with path.open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=["severity", "domain", "device", "subject", "message"])
        writer.writeheader()
        # Prevent spreadsheet applications from treating text as a formula.
        writer.writerows({key: "'" + val if val.startswith(("=", "+", "-", "@", "\t", "\r", "\n")) else val
                          for key, val in asdict(finding).items()} for finding in findings)
