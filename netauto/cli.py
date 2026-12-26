"""Command line entry point: audit, browse, plan or collect from an authorized lab."""
import argparse
from collections import Counter
from dataclasses import asdict
import logging
import json
from pathlib import Path

from .audit import run_audit
from .collector import collect, ssh_connector
from .configuration import ChangeProposal, configuration_diff, review_plan
from .inventory import load_devices
from .routing import longest_prefix_match
from .storage import export_csv, save_findings
from .parsers import extract_hostname, extract_routes
from .telemetry import throughput_mbps
from .dashboard import write_dashboard
from .benchmark import benchmark, benchmark_collection
from .synthetic import make_snapshot
from .scenarios import SCENARIOS, compare_scenario
from .sniper import normalize, graph_statistics, sqlite_snapshot, write_sniper


def read_json(path: Path) -> object:
    return json.loads(path.read_text(encoding="utf-8"))


def dump(value: object) -> None:
    print(json.dumps(value, indent=2, ensure_ascii=False))


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    audit = sub.add_parser("audit", help="Audit a local snapshot without connecting to a network")
    audit.add_argument("snapshot", type=Path)
    audit.add_argument("--out", type=Path, default=Path("reports"))
    query = sub.add_parser("query", help="Find longest matching routes in the local snapshot")
    query.add_argument("snapshot", type=Path)
    query.add_argument("device")
    query.add_argument("address")
    diff = sub.add_parser("diff", help="Compare local text configuration files")
    diff.add_argument("before", type=Path)
    diff.add_argument("after", type=Path)
    plan = sub.add_parser("plan", help="Generate offline review/rollback proposal")
    plan.add_argument("proposal", type=Path)
    hostname = sub.add_parser("hostname", help="Extract a hostname from an offline text example")
    hostname.add_argument("vendor", choices=["huawei", "juniper", "zte"])
    hostname.add_argument("snapshot", type=Path)
    routes = sub.add_parser("routes", help="Parse normalized route text")
    routes.add_argument("device")
    routes.add_argument("snapshot", type=Path)
    rate = sub.add_parser("throughput", help="Calculate Mbps from two sample counters")
    rate.add_argument("before", type=int)
    rate.add_argument("after", type=int)
    rate.add_argument("seconds", type=float)
    dashboard = sub.add_parser("dashboard", help="Build an interactive HTML report")
    dashboard.add_argument("snapshot", type=Path)
    dashboard.add_argument("--out", type=Path, default=Path("reports/dashboard.html"))
    sniper = sub.add_parser("sniper", help="Build an interactive network topology and utilization report")
    sniper.add_argument("snapshot", type=Path)
    sniper.add_argument("--sqlite", action="store_true", help="Read the documented SQLite schema")
    sniper.add_argument("--backend", choices=["builtin", "networkx"], default="builtin")
    sniper.add_argument("--out", type=Path, default=Path("reports/sniper.html"))
    generate = sub.add_parser("generate", help="Create a reproducible synthetic network snapshot")
    generate.add_argument("--devices", type=int, default=12)
    generate.add_argument("--ports-per-device", type=int, default=12)
    generate.add_argument("--seed", type=int, default=42)
    generate.add_argument("--faults", action="store_true")
    generate.add_argument("--out", type=Path, default=Path("reports/synthetic.json"))
    bench = sub.add_parser("benchmark", help="Measure the offline audit on a synthetic network")
    bench.add_argument("--devices", type=int, default=9000)
    bench.add_argument("--ports-per-device", type=int, default=12)
    bench.add_argument("--repeats", type=int, default=3)
    bench.add_argument("--seed", type=int, default=42)
    collection_bench = sub.add_parser("benchmark-collection", help="Compare sequential and parallel mock collection")
    collection_bench.add_argument("--devices", type=int, default=48)
    collection_bench.add_argument("--workers", type=int, default=8)
    collection_bench.add_argument("--delay", type=float, default=.005)
    scenario = sub.add_parser("scenario", help="Run an incident and recovery case study")
    scenario.add_argument("name", choices=SCENARIOS)
    ssh = sub.add_parser("collect", help="Read-only SSH for an authorized lab; output stays local")
    ssh.add_argument("inventory", type=Path)
    ssh.add_argument("--authorized-lab", action="store_true", required=True)
    ssh.add_argument("--workers", type=int, default=4)
    ssh.add_argument("--retries", type=int, default=1)
    ssh.add_argument("--verbose", action="store_true")
    ssh.add_argument("--out", type=Path, default=Path("reports/collection.json"))
    args = parser.parse_args(argv)
    try:
        if args.command == "audit":
            snapshot = read_json(args.snapshot)
            findings, routes = run_audit(snapshot)
            args.out.mkdir(parents=True, exist_ok=True)
            export_csv(args.out / "findings.csv", findings)
            save_findings(args.out / "findings.sqlite3", findings, snapshot["routes"])
            (args.out / "route_summary.json").write_text(json.dumps(routes, indent=2), encoding="utf-8")
            for finding in findings:
                print(f"{finding.severity.upper():7} {finding.domain:10} {finding.device}: {finding.subject} | {finding.message}")
            dump({"findings": dict(Counter(f.severity for f in findings)), "reports": str(args.out)})
        elif args.command == "query":
            snapshot = read_json(args.snapshot)
            dump(longest_prefix_match(snapshot["routes"], args.device, args.address))
        elif args.command == "diff":
            print(configuration_diff(args.before.read_text(encoding="utf-8"), args.after.read_text(encoding="utf-8")), end="")
        elif args.command == "plan":
            dump(review_plan(ChangeProposal(**read_json(args.proposal))))
        elif args.command == "hostname":
            print(extract_hostname(args.snapshot.read_text(encoding="utf-8"), args.vendor))
        elif args.command == "routes":
            dump(extract_routes(args.snapshot.read_text(encoding="utf-8"), args.device))
        elif args.command == "throughput":
            dump({"mbps": throughput_mbps(args.before, args.after, args.seconds)})
        elif args.command == "dashboard":
            write_dashboard(read_json(args.snapshot), args.out)
            print(f"Dashboard saved to {args.out}")
        elif args.command == "sniper":
            snapshot = sqlite_snapshot(args.snapshot) if args.sqlite else read_json(args.snapshot)
            write_sniper(snapshot, args.out, args.backend)
            dump({"report": str(args.out), "statistics": graph_statistics(normalize(snapshot), args.backend)})
        elif args.command == "generate":
            snap = make_snapshot(args.devices, args.ports_per_device, args.seed, args.faults)
            args.out.parent.mkdir(parents=True, exist_ok=True)
            args.out.write_text(json.dumps(snap, indent=2), encoding="utf-8")
            print(f"Synthetic snapshot saved to {args.out}")
        elif args.command == "benchmark":
            dump(benchmark(args.devices, args.ports_per_device, args.repeats, args.seed))
        elif args.command == "benchmark-collection":
            dump(benchmark_collection(args.devices, args.workers, args.delay))
        elif args.command == "scenario":
            dump(compare_scenario(args.name))
        elif args.command == "collect":
            if args.verbose:
                logger = logging.getLogger("netauto.collector")
                logger.setLevel(logging.INFO)
                handler = logging.StreamHandler()
                handler.setFormatter(logging.Formatter("%(levelname)s %(message)s"))
                logger.addHandler(handler)
                logger.propagate = False
            devices = load_devices(read_json(args.inventory))
            results = collect(devices, ssh_connector(), args.workers, args.retries)
            args.out.parent.mkdir(parents=True, exist_ok=True)
            args.out.write_text(json.dumps([asdict(r) for r in results], indent=2), encoding="utf-8")
            dump({"collected": len(results), "failed": sum(r.error is not None for r in results),
                  "output_file": str(args.out)})
            return int(any(r.error for r in results))
    except (OSError, ValueError, KeyError, TypeError, RuntimeError) as exc:
        parser.exit(2, f"Error: {exc}\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
