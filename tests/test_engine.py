import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from ops_runbook_agent.engine import analyze, classify  # noqa: E402
from ops_runbook_agent.redaction import redact  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]


class ClassifyTests(unittest.TestCase):
    def test_iis_503_example(self):
        text = (ROOT / "examples" / "iis-503.log").read_text(encoding="utf-8")
        report = analyze(text)
        self.assertEqual(report.category, "iis_app_pool")
        self.assertEqual(report.severity, "high")
        self.assertTrue(report.human_approval_required)
        self.assertIn("203.0.113.24", text)  # synthetic source IP
        self.assertNotIn("203.0.113.24", "\n".join(report.evidence))  # redacted in report

    def test_sql_timeout_example(self):
        text = (ROOT / "examples" / "sql-timeout.log").read_text(encoding="utf-8")
        self.assertEqual(analyze(text).category, "sql_timeout")

    def test_disk_full_example(self):
        text = (ROOT / "examples" / "disk-full.log").read_text(encoding="utf-8")
        self.assertEqual(analyze(text).category, "disk_capacity")

    def test_certificate_example(self):
        text = (ROOT / "examples" / "certificate-expired.log").read_text(encoding="utf-8")
        self.assertEqual(analyze(text).category, "certificate")

    def test_unknown_log(self):
        category, confidence, signals = classify("INFO everything looks normal")
        self.assertEqual(category, "unknown")
        self.assertEqual(confidence, 0.0)
        self.assertEqual(signals, [])


class RedactionTests(unittest.TestCase):
    def test_secrets_and_identifiers_are_masked(self):
        raw = (
            "login failed for CORP\\alice password=Hunter2 "
            "Authorization: Bearer abc123 contact alice@example.com from 198.51.100.7"
        )
        cleaned = redact(raw)
        self.assertNotIn("Hunter2", cleaned)
        self.assertNotIn("abc123", cleaned)
        self.assertNotIn("alice@example.com", cleaned)
        self.assertNotIn("198.51.100.7", cleaned)
        self.assertNotIn("CORP\\alice", cleaned)

    def test_loopback_is_kept(self):
        self.assertIn("127.0.0.1", redact("bound to 127.0.0.1:8080"))


if __name__ == "__main__":
    unittest.main()
