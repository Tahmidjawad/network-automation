"""Store normalized findings in SQLite and export CSV for operations reporting."""
from dataclasses import asdict
from pathlib import Path
import csv
import sqlite3

from .models import Finding


def save_findings(database: Path, findings: list[Finding]) -> None:
    """Persist each report as a transaction, replacing only the demo findings table."""
    db = sqlite3.connect(database)
    try:
        with db:
            db.execute("CREATE TABLE IF NOT EXISTS findings (severity TEXT, domain TEXT, device TEXT, subject TEXT, message TEXT)")
            db.execute("DELETE FROM findings")
            db.executemany("INSERT INTO findings VALUES (?, ?, ?, ?, ?)",
                           [tuple(asdict(finding).values()) for finding in findings])
    finally:
        db.close()


def export_csv(path: Path, findings: list[Finding]) -> None:
    with path.open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=["severity", "domain", "device", "subject", "message"])
        writer.writeheader()
        # Guard spreadsheet applications against interpreting arbitrary text as formulas.
        writer.writerows({key: "'" + val if val.startswith(("=", "+", "-", "@", "\t", "\r", "\n")) else val
                          for key, val in asdict(finding).items()} for finding in findings)
