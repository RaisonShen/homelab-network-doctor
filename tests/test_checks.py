import sys
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from homelab_network_doctor import checks
from homelab_network_doctor.dns import DnsAnswer


def fake_answer(addresses, rcode=0, error=None):
    return DnsAnswer(
        server="192.168.1.1",
        name="example.com",
        rcode=rcode,
        addresses=addresses,
        error=error,
    )


class CheckDnsTest(unittest.TestCase):
    def run_check(self, answer, **kwargs):
        with mock.patch.object(checks, "query_a", return_value=answer):
            return checks.check_dns("192.168.1.1", "example.com", **kwargs)

    def test_public_ok(self):
        result = self.run_check(fake_answer(["93.184.216.34"]))
        self.assertEqual(result.status, checks.OK)

    def test_blocked_normal_domain_fails(self):
        result = self.run_check(fake_answer(["0.0.0.0"]))
        self.assertEqual(result.status, checks.FAIL)
        self.assertIn("ad-blocking", result.detail)

    def test_blocked_ad_domain_ok(self):
        result = self.run_check(fake_answer(["0.0.0.0"]), expect_blocked=True)
        self.assertEqual(result.status, checks.OK)

    def test_fake_ip_warns(self):
        result = self.run_check(fake_answer(["198.18.0.5"]))
        self.assertEqual(result.status, checks.WARN)
        self.assertIn("fake-IP", result.detail)

    def test_no_answer_fails(self):
        result = self.run_check(fake_answer([], error="timed out"))
        self.assertEqual(result.status, checks.FAIL)

    def test_nxdomain(self):
        result = self.run_check(fake_answer([], rcode=3))
        self.assertEqual(result.status, checks.FAIL)
        self.assertIn("NXDOMAIN", result.detail)


if __name__ == "__main__":
    unittest.main()
