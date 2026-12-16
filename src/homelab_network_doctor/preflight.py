"""Pre-install checks: will your own DNS break the service you are adding?

Rule learned the hard way: before installing any service, resolve every
domain it needs through your ad-blocking DNS. Aggressive blocklists
sometimes swallow whole suffixes, and the service then fails in ways that
look like its own bug.
"""

from __future__ import annotations

from .checks import FAIL, OK, WARN, CheckResult
from .dns import DEFAULT_FAKE_IP_RANGES, classify_address, query_a


def preflight_domain(
    server: str,
    domain: str,
    *,
    timeout: float = 3.0,
    fake_ip_ranges: tuple[str, ...] = DEFAULT_FAKE_IP_RANGES,
) -> CheckResult:
    label = f"Preflight {domain} via {server}"
    answer = query_a(server, domain, timeout=timeout)
    if answer.error:
        return CheckResult(label, FAIL, f"DNS server did not answer: {answer.error}")
    if answer.rcode != 0 or not answer.addresses:
        return CheckResult(
            label,
            FAIL,
            f"{answer.rcode_name} with no addresses. If this domain is on a "
            "blocklist, allowlist this single domain "
            f"(@@||{domain}^ in AdGuard Home) — never a whole suffix.",
        )
    kinds = {classify_address(addr, fake_ip_ranges) for addr in answer.addresses}
    shown = ", ".join(answer.addresses)
    if kinds == {"blocked"}:
        return CheckResult(
            label,
            FAIL,
            f"blocked by your ad-blocking DNS ({shown}). Allowlist this "
            f"single domain (@@||{domain}^) or give the service a DoH "
            "fallback before installing.",
        )
    if "fake-ip" in kinds:
        return CheckResult(
            label,
            WARN,
            f"resolves to fake-IP {shown}. Fine behind the proxy core that "
            "issued it, but services with SSRF checks will refuse to "
            "connect. Prefer real DNS for server-side services.",
        )
    return CheckResult(label, OK, f"safe to install, resolves to {shown}")


def preflight(
    servers: list[str], domains: list[str], *, timeout: float = 3.0
) -> list[CheckResult]:
    return [
        preflight_domain(server, domain, timeout=timeout)
        for domain in domains
        for server in servers
    ]
