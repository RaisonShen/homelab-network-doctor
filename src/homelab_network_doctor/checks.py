"""Connectivity checks: DNS answers, TCP ports and HTTP endpoints."""

from __future__ import annotations

import socket
import time
import urllib.error
import urllib.request
from dataclasses import dataclass

from .dns import DEFAULT_FAKE_IP_RANGES, classify_address, query_a

OK = "ok"
WARN = "warn"
FAIL = "fail"


@dataclass
class CheckResult:
    name: str
    status: str  # ok | warn | fail
    detail: str


def check_dns(
    server: str,
    hostname: str,
    *,
    timeout: float = 3.0,
    fake_ip_ranges: tuple[str, ...] = DEFAULT_FAKE_IP_RANGES,
    expect_blocked: bool = False,
) -> CheckResult:
    """Resolve ``hostname`` via ``server`` and explain the answer.

    With ``expect_blocked=True`` (an ad/tracker domain) a 0.0.0.0 answer is
    the healthy outcome; for a normal domain it means your ad-blocking DNS
    is swallowing a domain some service needs.
    """
    label = f"DNS {server} -> {hostname}"
    answer = query_a(server, hostname, timeout=timeout)
    if answer.error:
        return CheckResult(label, FAIL, f"no answer: {answer.error}")
    if answer.rcode != 0:
        status = OK if expect_blocked else FAIL
        return CheckResult(label, status, f"{answer.rcode_name}, no addresses")
    if not answer.addresses:
        return CheckResult(label, WARN, "NOERROR but empty answer (CNAME only?)")

    kinds = {classify_address(addr, fake_ip_ranges) for addr in answer.addresses}
    shown = ", ".join(answer.addresses)
    if kinds == {"blocked"}:
        if expect_blocked:
            return CheckResult(label, OK, f"blocked as expected ({shown})")
        return CheckResult(
            label,
            FAIL,
            f"resolved to {shown}: an ad-blocking DNS list is intercepting "
            "this domain. Allowlist this single domain or give the service "
            "a DoH fallback.",
        )
    if "fake-ip" in kinds:
        return CheckResult(
            label,
            WARN,
            f"{shown} is a fake-IP. Fine for the proxy core that issued it, "
            "but services with SSRF checks will reject it, and a second "
            "router using a different fake-IP range will not understand it.",
        )
    return CheckResult(label, OK, shown)


def check_tcp(host: str, port: int, *, timeout: float = 3.0) -> CheckResult:
    label = f"TCP {host}:{port}"
    start = time.monotonic()
    try:
        with socket.create_connection((host, port), timeout=timeout):
            elapsed_ms = (time.monotonic() - start) * 1000
        return CheckResult(label, OK, f"connected in {elapsed_ms:.0f} ms")
    except OSError as exc:
        return CheckResult(label, FAIL, str(exc))


def check_http(url: str, *, timeout: float = 5.0) -> CheckResult:
    label = f"HTTP {url}"
    request = urllib.request.Request(url, headers={"User-Agent": "homelab-network-doctor"})
    start = time.monotonic()
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            elapsed_ms = (time.monotonic() - start) * 1000
            return CheckResult(
                label, OK, f"HTTP {response.status} in {elapsed_ms:.0f} ms"
            )
    except urllib.error.HTTPError as exc:
        # A 4xx/5xx still proves DNS, routing and TLS all work.
        return CheckResult(label, WARN, f"HTTP {exc.code} (reachable)")
    except (urllib.error.URLError, OSError) as exc:
        return CheckResult(label, FAIL, str(getattr(exc, "reason", exc)))
