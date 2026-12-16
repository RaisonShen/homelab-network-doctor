"""Command line interface.

Usage:
    homelab-network-doctor --config config.json          # full check
    homelab-network-doctor preflight --dns 192.168.1.1 --domain api.example.com
    homelab-network-doctor chains --config config.json   # gateway chains
    homelab-network-doctor guardian --config-file config.json \
        --rule-set adblock=/opt/open-box/etc/adblock.srs --dry-run
    homelab-network-doctor diagnose one-chain --config config.json
    homelab-network-doctor example-config > config.json
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from . import __version__
from .chains import Chain, check_chains
from .checks import FAIL, CheckResult, check_dns, check_http, check_tcp
from .diagnose import SYMPTOMS, diagnose
from .dns import DEFAULT_FAKE_IP_RANGES
from .guardian import apply_guardian
from .history import append_run, diff_against_previous
from .preflight import preflight
from .report import render_json, render_markdown, render_text

EXAMPLE_CONFIG = {
    "dns_servers": ["192.168.1.1"],
    "hostnames": ["example.com"],
    "blocked_hostnames": ["doubleclick.net"],
    "fake_ip_ranges": list(DEFAULT_FAKE_IP_RANGES),
    "tcp": [{"host": "192.168.1.1", "port": 53}],
    "http": ["https://example.com"],
    "chains": [
        {
            "name": "router-a",
            "gateway": "192.168.1.2",
            "dns": "192.168.1.2",
            "fake_ip_range": "198.18.0.0/16",
            "probe_host": "example.com",
        },
        {
            "name": "router-b",
            "gateway": "192.168.1.3",
            "dns": "192.168.1.3",
            "fake_ip_range": "198.19.0.0/16",
            "probe_host": "example.com",
        },
    ],
    "timeout": 3.0,
}


def run_checks(config: dict) -> list[CheckResult]:
    timeout = float(config.get("timeout", 3.0))
    fake_ranges = tuple(config.get("fake_ip_ranges") or DEFAULT_FAKE_IP_RANGES)
    results: list[CheckResult] = []

    for server in config.get("dns_servers", []):
        for hostname in config.get("hostnames", []):
            results.append(
                check_dns(
                    server, hostname, timeout=timeout, fake_ip_ranges=fake_ranges
                )
            )
        for hostname in config.get("blocked_hostnames", []):
            results.append(
                check_dns(
                    server,
                    hostname,
                    timeout=timeout,
                    fake_ip_ranges=fake_ranges,
                    expect_blocked=True,
                )
            )
    for entry in config.get("tcp", []):
        results.append(check_tcp(entry["host"], int(entry["port"]), timeout=timeout))
    for url in config.get("http", []):
        results.append(check_http(url, timeout=max(timeout, 5.0)))
    if config.get("chains"):
        results.extend(run_chain_checks(config))
    return results


def run_chain_checks(config: dict) -> list[CheckResult]:
    timeout = float(config.get("timeout", 3.0))
    chains = [
        Chain(
            name=entry["name"],
            gateway=entry["gateway"],
            dns=entry["dns"],
            fake_ip_range=entry.get("fake_ip_range"),
            probe_host=entry.get("probe_host", "example.com"),
        )
        for entry in config.get("chains", [])
    ]
    return check_chains(chains, timeout=timeout)


def load_config(args: argparse.Namespace) -> dict:
    if args.config:
        config = json.loads(Path(args.config).read_text(encoding="utf-8"))
    elif args.dns or args.host or args.blocked_host:
        # Explicit flags mean "check exactly this", not the example config.
        config = {"dns_servers": ["192.168.1.1"], "hostnames": [], "blocked_hostnames": []}
    else:
        config = dict(EXAMPLE_CONFIG)
    if args.dns:
        config["dns_servers"] = args.dns
    if args.host:
        config["hostnames"] = args.host
    if args.blocked_host:
        config["blocked_hostnames"] = args.blocked_host
    config["timeout"] = args.timeout
    return config


def emit(args: argparse.Namespace, results: list[CheckResult]) -> int:
    renderer = {
        "text": render_text,
        "markdown": render_markdown,
        "json": render_json,
    }[args.format]
    report = renderer(results)
    print(report)
    if args.history:
        for note in diff_against_previous(args.history, results):
            print(f"history: {note}")
        append_run(args.history, results)
    if args.output:
        Path(args.output).write_text(report + "\n", encoding="utf-8")
    return 1 if any(r.status == FAIL for r in results) else 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="homelab-network-doctor",
        description=(
            "Diagnose home-lab gateway, DNS, fake-IP and ad-blocking "
            "problems in one report."
        ),
    )
    parser.add_argument("--version", action="version", version=__version__)
    parser.add_argument("--config", help="path to a JSON config file")
    parser.add_argument(
        "--dns", action="append", default=[], help="DNS server to query (repeatable)"
    )
    parser.add_argument(
        "--host", action="append", default=[], help="hostname to resolve (repeatable)"
    )
    parser.add_argument(
        "--blocked-host",
        action="append",
        default=[],
        help="ad/tracker hostname that should be blocked (repeatable)",
    )
    parser.add_argument(
        "--domain",
        action="append",
        default=[],
        help="preflight: service domain to verify before installing (repeatable)",
    )
    parser.add_argument("--config-file", help="guardian: sing-box config.json path")
    parser.add_argument(
        "--rule-set",
        action="append",
        default=[],
        help="guardian: tag=/path/to/rules.srs (repeatable)",
    )
    parser.add_argument(
        "--dry-run", action="store_true", help="guardian: report, do not write"
    )
    parser.add_argument(
        "--history",
        help="append this run to a JSONL history file and diff vs previous",
    )
    parser.add_argument(
        "--format", choices=("text", "markdown", "json"), default="text"
    )
    parser.add_argument("--output", help="also write the report to this file")
    parser.add_argument("--timeout", type=float, default=3.0)
    parser.add_argument(
        "command",
        nargs="?",
        choices=(
            "check",
            "preflight",
            "chains",
            "guardian",
            "diagnose",
            "example-config",
        ),
        default="check",
    )
    parser.add_argument(
        "symptom",
        nargs="?",
        choices=tuple(SYMPTOMS),
        help="diagnose: " + "; ".join(f"{k} ({v})" for k, v in SYMPTOMS.items()),
    )
    args = parser.parse_args(argv)

    if args.command == "example-config":
        print(json.dumps(EXAMPLE_CONFIG, indent=2))
        return 0

    if args.command == "guardian":
        if not args.config_file or not args.rule_set:
            parser.error("guardian needs --config-file and at least one --rule-set")
        rule_sets = {}
        for entry in args.rule_set:
            tag, sep, path = entry.partition("=")
            if not sep:
                parser.error(f"--rule-set must be tag=path, got {entry!r}")
            rule_sets[tag] = path
        try:
            changes = apply_guardian(
                args.config_file, rule_sets, dry_run=args.dry_run
            )
        except (OSError, ValueError) as exc:
            print(f"guardian failed: {exc}", file=sys.stderr)
            return 1
        if changes:
            verb = "would change" if args.dry_run else "changed"
            for change in changes:
                print(f"{verb}: {change}")
            if not args.dry_run:
                print(
                    "next: validate with your core (e.g. sing-box check), "
                    "restart it, then re-run the doctor to verify."
                )
        else:
            print("guardian: ad-blocking layers already present, nothing to do")
        return 0

    config = load_config(args)

    if args.command == "preflight":
        if not args.domain:
            parser.error("preflight needs at least one --domain")
        results = preflight(
            config["dns_servers"], args.domain, timeout=args.timeout
        )
        return emit(args, results)

    if args.command == "chains":
        if not config.get("chains"):
            parser.error("no chains in config; see example-config")
        return emit(args, run_chain_checks(config))

    results = run_checks(config)
    if args.command == "diagnose":
        if not args.symptom:
            parser.error("diagnose needs a symptom, e.g. diagnose one-chain")
        code = emit(args, results)
        print()
        for item in diagnose(args.symptom, results):
            print(item.render())
            print()
        return code

    return emit(args, results)


if __name__ == "__main__":
    sys.exit(main())
