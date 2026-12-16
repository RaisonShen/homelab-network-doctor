"""Command line interface.

Usage:
    homelab-network-doctor --config config.json
    homelab-network-doctor --dns 192.168.1.1 --host example.com
    homelab-network-doctor example-config > config.json
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from . import __version__
from .checks import FAIL, CheckResult, check_dns, check_http, check_tcp
from .dns import DEFAULT_FAKE_IP_RANGES
from .report import render_json, render_markdown, render_text

EXAMPLE_CONFIG = {
    "dns_servers": ["192.168.1.1"],
    "hostnames": ["example.com"],
    "blocked_hostnames": ["doubleclick.net"],
    "fake_ip_ranges": list(DEFAULT_FAKE_IP_RANGES),
    "tcp": [{"host": "192.168.1.1", "port": 53}],
    "http": ["https://example.com"],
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
    return results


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
        "--format", choices=("text", "markdown", "json"), default="text"
    )
    parser.add_argument("--output", help="also write the report to this file")
    parser.add_argument("--timeout", type=float, default=3.0)
    parser.add_argument(
        "command",
        nargs="?",
        choices=("check", "example-config"),
        default="check",
        help="'example-config' prints a starter config and exits",
    )
    args = parser.parse_args(argv)

    if args.command == "example-config":
        print(json.dumps(EXAMPLE_CONFIG, indent=2))
        return 0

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

    results = run_checks(config)
    renderer = {
        "text": render_text,
        "markdown": render_markdown,
        "json": render_json,
    }[args.format]
    report = renderer(results)
    print(report)
    if args.output:
        Path(args.output).write_text(report + "\n", encoding="utf-8")
    return 1 if any(r.status == FAIL for r in results) else 0


if __name__ == "__main__":
    sys.exit(main())
