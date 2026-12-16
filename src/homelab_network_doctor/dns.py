"""Minimal DNS A-record client built on the standard library only.

A hand-rolled client matters for home-lab diagnosis: the whole point is to
ask a *specific* DNS server (your router, your AdGuard Home, your ISP) what
it answers, instead of whatever the operating system happens to use.
"""

from __future__ import annotations

import ipaddress
import random
import socket
import struct
from dataclasses import dataclass, field

QTYPE_A = 1
QCLASS_IN = 1

RCODE_NAMES = {
    0: "NOERROR",
    1: "FORMERR",
    2: "SERVFAIL",
    3: "NXDOMAIN",
    4: "NOTIMP",
    5: "REFUSED",
}


@dataclass
class DnsAnswer:
    server: str
    name: str
    rcode: int = 0
    addresses: list[str] = field(default_factory=list)
    error: str | None = None

    @property
    def rcode_name(self) -> str:
        return RCODE_NAMES.get(self.rcode, f"RCODE{self.rcode}")


def build_query(name: str, query_id: int | None = None) -> bytes:
    """Build a single-question DNS query packet for an A record."""
    if query_id is None:
        query_id = random.randint(0, 0xFFFF)
    header = struct.pack(">HHHHHH", query_id, 0x0100, 1, 0, 0, 0)
    qname = b""
    for label in name.rstrip(".").split("."):
        encoded = label.encode("idna")
        if not encoded or len(encoded) > 63:
            raise ValueError(f"invalid DNS label in {name!r}")
        qname += bytes([len(encoded)]) + encoded
    qname += b"\x00"
    return header + qname + struct.pack(">HH", QTYPE_A, QCLASS_IN)


def _skip_name(data: bytes, offset: int) -> int:
    """Return the offset just past a possibly-compressed domain name."""
    jumped = False
    end = offset
    hops = 0
    while True:
        if offset >= len(data):
            raise ValueError("truncated DNS name")
        length = data[offset]
        if length == 0:
            if not jumped:
                end = offset + 1
            return end
        if length & 0xC0 == 0xC0:
            if offset + 1 >= len(data):
                raise ValueError("truncated DNS compression pointer")
            pointer = ((length & 0x3F) << 8) | data[offset + 1]
            if not jumped:
                end = offset + 2
                jumped = True
            offset = pointer
            hops += 1
            if hops > 20:
                raise ValueError("DNS compression pointer loop")
            continue
        offset += 1 + length


def parse_response(data: bytes) -> tuple[int, list[str]]:
    """Parse a DNS response, returning (rcode, [IPv4 addresses])."""
    if len(data) < 12:
        raise ValueError("DNS response too short")
    _qid, flags, qdcount, ancount, _ns, _ar = struct.unpack(">HHHHHH", data[:12])
    rcode = flags & 0x000F
    offset = 12
    for _ in range(qdcount):
        offset = _skip_name(data, offset) + 4
    addresses: list[str] = []
    for _ in range(ancount):
        offset = _skip_name(data, offset)
        if offset + 10 > len(data):
            raise ValueError("truncated DNS answer")
        rtype, _rclass, _ttl, rdlength = struct.unpack(
            ">HHIH", data[offset : offset + 10]
        )
        offset += 10
        rdata = data[offset : offset + rdlength]
        if rtype == QTYPE_A and rdlength == 4:
            addresses.append(socket.inet_ntoa(rdata))
        offset += rdlength
    return rcode, addresses


def query_a(server: str, name: str, timeout: float = 3.0, port: int = 53) -> DnsAnswer:
    """Ask ``server`` for the A record of ``name`` over UDP."""
    answer = DnsAnswer(server=server, name=name)
    try:
        packet = build_query(name)
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as sock:
            sock.settimeout(timeout)
            sock.sendto(packet, (server, port))
            data, _addr = sock.recvfrom(4096)
        answer.rcode, answer.addresses = parse_response(data)
    except (OSError, ValueError) as exc:
        answer.error = str(exc)
    return answer


# OpenClash defaults to 198.18.0.0/16 and sing-box commonly uses
# 198.19.0.0/16; both live inside 198.18.0.0/15.
DEFAULT_FAKE_IP_RANGES = ("198.18.0.0/15",)


def classify_address(
    address: str, fake_ip_ranges: tuple[str, ...] = DEFAULT_FAKE_IP_RANGES
) -> str:
    """Classify one resolved address for a human-readable report.

    Returns one of: ``blocked`` (0.0.0.0, typical of ad-blocking DNS),
    ``fake-ip``, ``private``, ``public`` or ``invalid``.
    """
    try:
        ip = ipaddress.ip_address(address)
    except ValueError:
        return "invalid"
    if ip.is_unspecified:
        return "blocked"
    for cidr in fake_ip_ranges:
        if ip in ipaddress.ip_network(cidr, strict=False):
            return "fake-ip"
    if ip.is_private or ip.is_loopback or ip.is_link_local:
        return "private"
    return "public"
