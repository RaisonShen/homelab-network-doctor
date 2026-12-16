"""Symptom-first diagnosis: evidence -> likely cause -> suggested action.

Never a bare verdict. Each diagnosis states what was observed, what it
probably means, and the smallest next step — the order that keeps you
from rebooting the wrong box at 1 a.m.
"""

from __future__ import annotations

from dataclasses import dataclass

from .checks import FAIL, WARN, CheckResult


@dataclass
class Diagnosis:
    evidence: str
    likely_cause: str
    action: str

    def render(self) -> str:
        return (
            f"Evidence: {self.evidence}\n"
            f"Likely cause: {self.likely_cause}\n"
            f"Suggested action: {self.action}"
        )


SYMPTOMS = {
    "internet-down": "Nothing external opens, LAN still works",
    "one-site": "One site/service broken, everything else fine",
    "ads-back": "Ads are back; ad-blocking stopped working",
    "one-chain": "One gateway chain dead, the other works",
    "service-install": "A newly installed service cannot connect out",
}


def diagnose(symptom: str, results: list[CheckResult]) -> list[Diagnosis]:
    failures = [r for r in results if r.status == FAIL]
    warnings = [r for r in results if r.status == WARN]
    diagnoses: list[Diagnosis] = []

    blocked = [r for r in failures if "ad-blocking" in r.detail or "blocked" in r.detail]
    fake = [r for r in warnings + failures if "fake-IP" in r.detail]
    dns_dead = [r for r in failures if r.name.startswith("DNS") and "no answer" in r.detail]
    tcp_dead = [r for r in failures if r.name.startswith(("TCP", "Chain"))]

    if symptom == "internet-down":
        if dns_dead and tcp_dead:
            diagnoses.append(Diagnosis(
                "DNS servers do not answer and gateway ports are unreachable.",
                "The shared uplink (modem PPPoE session or ISP line), not "
                "your routers — independent devices fail together.",
                "Restart the modem, wait for it to re-dial, then the main "
                "router. Leave the soft-routers alone; they recover alone.",
            ))
        elif dns_dead:
            diagnoses.append(Diagnosis(
                "Gateways answer but DNS does not.",
                "The DNS service on the router/AdGuard box is down or its "
                "upstream is dead.",
                "Check the DNS service status and upstream; test a public "
                "resolver to separate local from upstream failure.",
            ))
    elif symptom == "one-site":
        if blocked:
            diagnoses.append(Diagnosis(
                f"{blocked[0].name}: {blocked[0].detail}",
                "Your blocklist is intercepting a domain this site needs.",
                "Allowlist that single domain; never a whole suffix.",
            ))
        elif fake:
            diagnoses.append(Diagnosis(
                f"{fake[0].name}: {fake[0].detail}",
                "The site is being reached via a fake-IP it cannot use, or "
                "via the wrong gateway chain.",
                "Pin this domain to one chain and verify on the client.",
            ))
    elif symptom == "ads-back":
        diagnoses.append(Diagnosis(
            "Ad/tracker domains resolve to real addresses again.",
            "A panel deploy regenerated the core config and wiped the "
            "hand-written ad-blocking layers, or the guardian that "
            "restores them is failing silently (check its file paths).",
            "Run the guardian in dry-run, read its output, then apply and "
            "re-test an ad domain. Put the guardian on a timer.",
        ))
    elif symptom == "one-chain":
        chain_fail = [r for r in failures if "outside" in r.detail]
        if chain_fail:
            diagnoses.append(Diagnosis(
                f"{chain_fail[0].name}: {chain_fail[0].detail}",
                "Clients on this chain use another router's DNS, so they "
                "hold fake-IPs this gateway never issued.",
                "Make gateway and DNS come from the same chain; re-test "
                "from a real client, not only the dashboard.",
            ))
        else:
            diagnoses.append(Diagnosis(
                "One chain fails checks the other passes.",
                "Chain-local problem: its DNS, its core, or a stale "
                "group/member reference after a subscription refresh.",
                "Compare both chains' reports line by line; fix only the "
                "differing layer, one change at a time.",
            ))
    elif symptom == "service-install":
        if blocked:
            diagnoses.append(Diagnosis(
                f"{blocked[0].name}: {blocked[0].detail}",
                "Pre-install DNS interception: the service's own domains "
                "are on your blocklist.",
                "Allowlist the single domains, or give the service DoH. "
                "Run preflight before every install from now on.",
            ))
        elif fake:
            diagnoses.append(Diagnosis(
                f"{fake[0].name}: {fake[0].detail}",
                "The service rejects fake-IP answers (SSRF protection).",
                "Give server-side services real DNS answers.",
            ))

    if not diagnoses:
        diagnoses.append(Diagnosis(
            "Checks do not isolate a single failing layer yet.",
            "Insufficient evidence; guessing now wastes the one change "
            "you can verify.",
            "Run the full check with history enabled, reproduce on a real "
            "client, and compare against the last green run.",
        ))
    return diagnoses
