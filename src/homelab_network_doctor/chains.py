"""Gateway-chain validation for multi-router home labs.

A "chain" is one self-consistent path a client can take: a gateway plus
the DNS server that belongs with it. The classic failure is mixing chains
— gateway from router B, DNS answers (fake-IPs) issued by router A — so B
receives addresses it never issued and cannot map back to domains. The
dashboard looks healthy; international traffic is silently dead.
"""

from __future__ import annotations

import ipaddress
from dataclasses import dataclass

from .checks import FAIL, OK, WARN, CheckResult, check_tcp
from .dns import classify_address, query_a


@dataclass
class Chain:
    name: str
    gateway: str
    dns: str
    fake_ip_range: str | None = None  # e.g. "198.18.0.0/16"
    probe_host: str = "example.com"


def check_chain(chain: Chain, *, timeout: float = 3.0) -> list[CheckResult]:
    results = [check_tcp(chain.gateway, 53, timeout=timeout)]
    results[0] = CheckResult(
        f"Chain {chain.name}: gateway {chain.gateway}:53",
        results[0].status,
        results[0].detail,
    )

    label = f"Chain {chain.name}: DNS {chain.dns} -> {chain.probe_host}"
    answer = query_a(chain.dns, chain.probe_host, timeout=timeout)
    if answer.error:
        results.append(CheckResult(label, FAIL, f"no answer: {answer.error}"))
        return results
    if not answer.addresses:
        results.append(
            CheckResult(label, FAIL, f"{answer.rcode_name}, no addresses")
        )
        return results

    shown = ", ".join(answer.addresses)
    kinds = {classify_address(addr) for addr in answer.addresses}
    if kinds == {"blocked"}:
        results.append(
            CheckResult(
                label,
                FAIL,
                f"{shown}: this chain's DNS is blocklisting the probe "
                "domain; clients on this chain will see random breakage.",
            )
        )
        return results

    if "fake-ip" in kinds:
        if not chain.fake_ip_range:
            results.append(
                CheckResult(
                    label,
                    WARN,
                    f"{shown} is a fake-IP but the chain declares no "
                    "fake_ip_range, so consistency cannot be verified.",
                )
            )
            return results
        network = ipaddress.ip_network(chain.fake_ip_range, strict=False)
        foreign = [
            addr
            for addr in answer.addresses
            if classify_address(addr) == "fake-ip"
            and ipaddress.ip_address(addr) not in network
        ]
        if foreign:
            results.append(
                CheckResult(
                    label,
                    FAIL,
                    f"DNS answers {', '.join(foreign)} are fake-IPs outside "
                    f"this chain's range {chain.fake_ip_range}. Another "
                    "router issued them; this gateway cannot map them back. "
                    "Point clients at this chain's own DNS.",
                )
            )
            return results
        results.append(
            CheckResult(
                label, OK, f"{shown} inside this chain's fake-IP range"
            )
        )
        return results

    results.append(CheckResult(label, OK, shown))
    return results


def check_chains(chains: list[Chain], *, timeout: float = 3.0) -> list[CheckResult]:
    results: list[CheckResult] = []
    for chain in chains:
        results.extend(check_chain(chain, timeout=timeout))
    return results
