import json
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from homelab_network_doctor.checks import FAIL, OK, WARN, CheckResult
from homelab_network_doctor.report import (
    render_json,
    render_markdown,
    render_text,
    summarize,
)

RESULTS = [
    CheckResult("DNS a", OK, "1.2.3.4"),
    CheckResult("DNS b", WARN, "fake-ip"),
    CheckResult("TCP c", FAIL, "refused"),
]


class ReportTest(unittest.TestCase):
    def test_summarize(self):
        self.assertEqual(summarize(RESULTS), {OK: 1, WARN: 1, FAIL: 1})

    def test_text(self):
        text = render_text(RESULTS)
        self.assertIn("[FAIL] TCP c", text)
        self.assertIn("1 ok, 1 warning(s), 1 failure(s)", text)

    def test_markdown(self):
        self.assertIn("**DNS a**", render_markdown(RESULTS))

    def test_json(self):
        payload = json.loads(render_json(RESULTS))
        self.assertEqual(payload["summary"][FAIL], 1)
        self.assertEqual(len(payload["checks"]), 3)


if __name__ == "__main__":
    unittest.main()
