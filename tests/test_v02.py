import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from homelab_network_doctor import chains, preflight
from homelab_network_doctor.checks import FAIL, OK, WARN, CheckResult
from homelab_network_doctor.diagnose import diagnose
from homelab_network_doctor.dns import DnsAnswer
from homelab_network_doctor.guardian import apply_guardian, ensure_adblock_layers
from homelab_network_doctor.history import append_run, diff_against_previous


def answer(addresses, rcode=0):
    return DnsAnswer(server="192.168.1.1", name="x", rcode=rcode, addresses=addresses)


class PreflightTest(unittest.TestCase):
    def run_pf(self, ans):
        with mock.patch.object(preflight, "query_a", return_value=ans):
            return preflight.preflight_domain("192.168.1.1", "api.example.com")

    def test_safe(self):
        self.assertEqual(self.run_pf(answer(["1.2.3.4"])).status, OK)

    def test_blocked_suggests_single_domain_allowlist(self):
        result = self.run_pf(answer(["0.0.0.0"]))
        self.assertEqual(result.status, FAIL)
        self.assertIn("@@||api.example.com^", result.detail)

    def test_fake_ip_warns_ssrf(self):
        result = self.run_pf(answer(["198.18.0.9"]))
        self.assertEqual(result.status, WARN)
        self.assertIn("SSRF", result.detail)


class ChainsTest(unittest.TestCase):
    def run_chain(self, ans, fake_range="198.19.0.0/16"):
        chain = chains.Chain(
            name="b", gateway="192.168.1.3", dns="192.168.1.3",
            fake_ip_range=fake_range,
        )
        with mock.patch.object(chains, "query_a", return_value=ans), \
             mock.patch.object(
                 chains, "check_tcp",
                 return_value=CheckResult("TCP", OK, "connected"),
             ):
            return chains.check_chain(chain)

    def test_own_fake_ip_ok(self):
        self.assertEqual(self.run_chain(answer(["198.19.1.2"]))[1].status, OK)

    def test_foreign_fake_ip_fails(self):
        result = self.run_chain(answer(["198.18.1.2"]))[1]
        self.assertEqual(result.status, FAIL)
        self.assertIn("outside", result.detail)

    def test_public_ok(self):
        self.assertEqual(self.run_chain(answer(["1.2.3.4"]))[1].status, OK)


class GuardianTest(unittest.TestCase):
    def test_idempotent(self):
        config = {"route": {"rules": [], "rule_set": []}}
        config, changes = ensure_adblock_layers(config, {"adblock": "/x.srs"})
        self.assertEqual(len(changes), 2)
        config, changes = ensure_adblock_layers(config, {"adblock": "/x.srs"})
        self.assertEqual(changes, [])

    def test_apply_and_backup(self):
        with tempfile.TemporaryDirectory() as tmp:
            cfg = Path(tmp) / "config.json"
            rules = Path(tmp) / "adblock.srs"
            rules.write_bytes(b"fake")
            cfg.write_text(json.dumps({"route": {"rules": []}}))
            changes = apply_guardian(cfg, {"adblock": str(rules)})
            self.assertEqual(len(changes), 2)
            self.assertTrue(Path(str(cfg) + ".bak-guardian").exists())
            self.assertEqual(apply_guardian(cfg, {"adblock": str(rules)}), [])

    def test_missing_rule_file_is_loud(self):
        with tempfile.TemporaryDirectory() as tmp:
            cfg = Path(tmp) / "config.json"
            cfg.write_text("{}")
            with self.assertRaises(FileNotFoundError):
                apply_guardian(cfg, {"adblock": "/nonexistent.srs"})


class HistoryTest(unittest.TestCase):
    def test_diff_new_failure_and_recovery(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "history.jsonl"
            append_run(path, [CheckResult("DNS a", OK, "")])
            notes = diff_against_previous(path, [CheckResult("DNS a", FAIL, "")])
            self.assertIn("NEW FAILURE", notes[0])
            append_run(path, [CheckResult("DNS a", FAIL, "")])
            notes = diff_against_previous(path, [CheckResult("DNS a", OK, "")])
            self.assertIn("recovered", notes[0])


class DiagnoseTest(unittest.TestCase):
    def test_ads_back_points_at_guardian(self):
        items = diagnose("ads-back", [])
        self.assertIn("guardian", items[0].action)

    def test_one_chain_foreign_fake_ip(self):
        results = [CheckResult("Chain b", FAIL, "fake-IPs outside this chain")]
        items = diagnose("one-chain", results)
        self.assertIn("same chain", items[0].action)

    def test_render_has_three_parts(self):
        text = diagnose("internet-down", [])[0].render()
        for part in ("Evidence:", "Likely cause:", "Suggested action:"):
            self.assertIn(part, text)


if __name__ == "__main__":
    unittest.main()
