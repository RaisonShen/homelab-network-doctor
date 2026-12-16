import socket
import struct
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from homelab_network_doctor.dns import build_query, classify_address, parse_response


def make_response(addresses, rcode=0):
    header = struct.pack(">HHHHHH", 0x1234, 0x8180 | rcode, 1, len(addresses), 0, 0)
    question = b"\x07example\x03com\x00" + struct.pack(">HH", 1, 1)
    answers = b""
    for address in addresses:
        answers += b"\xc0\x0c" + struct.pack(">HHIH", 1, 1, 300, 4)
        answers += socket.inet_aton(address)
    return header + question + answers


class BuildQueryTest(unittest.TestCase):
    def test_query_shape(self):
        packet = build_query("example.com", query_id=0x1234)
        qid, flags, qdcount, ancount, _, _ = struct.unpack(">HHHHHH", packet[:12])
        self.assertEqual((qid, qdcount, ancount), (0x1234, 1, 0))
        self.assertTrue(flags & 0x0100)  # recursion desired
        self.assertIn(b"\x07example\x03com\x00", packet)


class ParseResponseTest(unittest.TestCase):
    def test_single_answer(self):
        rcode, addresses = parse_response(make_response(["93.184.216.34"]))
        self.assertEqual(rcode, 0)
        self.assertEqual(addresses, ["93.184.216.34"])

    def test_multiple_answers(self):
        _, addresses = parse_response(make_response(["1.2.3.4", "5.6.7.8"]))
        self.assertEqual(addresses, ["1.2.3.4", "5.6.7.8"])

    def test_nxdomain(self):
        rcode, addresses = parse_response(make_response([], rcode=3))
        self.assertEqual((rcode, addresses), (3, []))

    def test_truncated(self):
        with self.assertRaises(ValueError):
            parse_response(b"\x00\x01")


class ClassifyTest(unittest.TestCase):
    def test_blocked(self):
        self.assertEqual(classify_address("0.0.0.0"), "blocked")

    def test_fake_ip_both_ranges(self):
        self.assertEqual(classify_address("198.18.1.2"), "fake-ip")
        self.assertEqual(classify_address("198.19.1.2"), "fake-ip")

    def test_private_and_public(self):
        self.assertEqual(classify_address("192.168.1.1"), "private")
        self.assertEqual(classify_address("93.184.216.34"), "public")

    def test_invalid(self):
        self.assertEqual(classify_address("not-an-ip"), "invalid")


if __name__ == "__main__":
    unittest.main()
