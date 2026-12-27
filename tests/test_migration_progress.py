import json
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
from migration_progress import read_progress, summarize, VERIFIED

RUN = "0123456789abcdef" * 2
RESUMED = "fedcba9876543210" * 2
NEXT_BOOT = "1111111111111111" * 2
TOTAL = 1_000_000_000_000
OFFSET = 50_000_000_000


def record(at, msg, run=RUN, **fields):
    return json.dumps(dict(MESSAGE=msg, _SYSTEMD_INVOCATION_ID=run,
                           __REALTIME_TIMESTAMP=str(at * 1_000_000), **fields))


def model(*rows, now=340):
    return summarize("\n".join(rows), now, TOTAL, OFFSET, RUN)


class MigrationTest(unittest.TestCase):
    def test_transfer_ignores_rsync_speed_and_old_samples(self):
        got = model(record(19, "rsync 10,000 0% 5.00TB/s 0:01:00"),
                    record(40, "rsync 100,000,000,000 10% 5.00TB/s 0:01:00"),
                    record(320, "rsync 114,000,000,000 11% 5.00TB/s 0:01:00"))
        self.assertEqual(got["percentage"], 16.4)
        self.assertEqual(got["copied_bytes"], 164_000_000_000)
        self.assertEqual(got["bytes_per_second"], 50_000_000)
        self.assertEqual(got["eta_seconds"], 16_720)

    def test_copy_cap_and_stale(self):
        got = model(record(320, "rsync 999,000,000,000 99%"), now=500)
        self.assertEqual(got["percentage"], 99.9)
        self.assertTrue(got["stale"])
        self.assertIsNone(got["eta_seconds"])

    def test_reset_and_zero_throughput(self):
        got = model(record(40, "rsync 200,000 1%"),
                    record(200, "rsync 100,000 0%"),
                    record(320, "rsync 100,000 0%"))
        self.assertEqual(got["bytes_per_second"], 0)
        self.assertIsNone(got["eta_seconds"])

    def test_verify_and_explicit_success(self):
        rows = [record(150, "rsync 900,000,000,000 90%"),
                record(200, "Starting full byte comparison, both mounts read-only."),
                record(320, "Comparing 42.50% (1,536.20 GiB)")]
        got = model(*rows)
        self.assertEqual((got["phase"], got["percentage"]), ("verifying", 42.5))
        self.assertEqual(model(*rows, record(330, "Comparing 100.00%"))["percentage"], 99.9)
        self.assertEqual(model(*rows, record(330, VERIFIED, run="other"))["phase"], "verifying")
        got = model(*rows, record(330, VERIFIED))
        self.assertEqual((got["phase"], got["percentage"], got["completed_seconds_ago"]),
                         ("complete", 100, 10))

    def test_journal_failure(self):
        for message in ("Failed with result 'exit-code'.", "Deactivated successfully."):
            self.assertEqual(model(record(320, "rsync 100 0%"),
                                   record(330, "tardis-recover.service: " + message,
                                          run=None, UNIT="tardis-recover.service"))["phase"], "failed")

    def test_resumes_without_guessing_overall_percent_or_eta(self):
        got = model(record(140, "rsync 700,000,000,000 70%"),
                    record(160, "tardis-recover.service: Deactivated successfully.",
                           run=None, UNIT="tardis-recover.service"),
                    record(200, "rsync 4,000,000,000 0%", run=RESUMED),
                    record(300, "rsync 9,000,000,000 1%", run=RESUMED))
        self.assertEqual(got["phase"], "copying")
        self.assertFalse(got["stale"])
        self.assertEqual(got["run_bytes"], 9_000_000_000)
        self.assertEqual(got["bytes_per_second"], 50_000_000)
        for key in ("percentage", "copied_bytes", "eta_seconds"):
            self.assertIsNone(got[key], got)

    def test_first_sample_on_new_boot_does_not_use_old_offset(self):
        got = model(record(320, "rsync 8,000,000,000 1%", run=NEXT_BOOT))
        self.assertEqual((got["phase"], got["run_bytes"]), ("copying", 8_000_000_000))
        self.assertIsNone(got["bytes_per_second"])
        self.assertIsNone(got["percentage"])

    def test_new_activation_waits_and_ignores_late_old_results(self):
        rows = [record(100, "rsync 100 0%"),
                record(200, "Started tardis-recover.service.", run=None,
                       _SYSTEMD_UNIT="init.scope", UNIT="tardis-recover.service",
                       INVOCATION_ID=RESUMED),
                record(220, VERIFIED),
                record(225, "ERROR: old activation")]
        got = model(*rows)
        self.assertEqual(got["phase"], "waiting")
        self.assertIsNone(got["percentage"])
        self.assertTrue(got["stale"])
        self.assertEqual(model(*rows, record(330, "rsync 10 0%", run=RESUMED))["phase"], "copying")

    def test_resumed_verification_remains_independent(self):
        rows = [record(250, "Comparing 42.50%", run=RESUMED),
                record(320, "Comparing 100.00%", run=RESUMED)]
        self.assertEqual(model(*rows)["percentage"], 99.9)
        self.assertEqual(model(*rows, record(330, VERIFIED, run=RESUMED))["percentage"], 100)
        self.assertEqual(model(*rows, record(330, "VERIFY ERROR: mismatch", run=RESUMED))["phase"],
                         "failed")

    def test_empty_or_unrelated_boot_does_not_report_progress(self):
        got = model(record(330, VERIFIED, run=RESUMED, _SYSTEMD_UNIT="other.service"),
                    record(332, VERIFIED, run=None, UNIT="tardis-recover.service"),
                    "{malformed")
        self.assertEqual(got["phase"], "waiting")
        self.assertTrue(got["stale"])
        self.assertIsNone(got["percentage"])

    def test_no_config_does_not_connect(self):
        with TemporaryDirectory() as temp, patch.object(Path, "home", return_value=Path(temp)), patch(
                "migration_progress.subprocess.run") as run:
            self.assertEqual(read_progress(), {"phase": "disabled"})
            run.assert_not_called()


if __name__ == "__main__":
    unittest.main()
