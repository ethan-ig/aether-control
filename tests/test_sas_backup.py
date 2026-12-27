import json
from pathlib import Path
import runpy
import subprocess
from tempfile import TemporaryDirectory
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from sas_backup import read_backup, snapshot

WORKER = Path(__file__).resolve().parent.parent / "support/tardis-sas-backup.py"


class SasBackupTest(unittest.TestCase):
    def setUp(self):
        self.temp = TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.home = Path(self.temp.name)
        self.dir = self.home / ".config/aether-control"
        self.dir.mkdir(parents=True)
        (self.dir / "sas-backup.json").write_text('{"host":"node.example"}')
        self.state = {"phase": "copying", "done": 45, "total": 100, "at": 1000}

    def test_checkpoint_survives_pi_restart_and_unreachable_host(self):
        with patch.object(Path, "home", return_value=self.home), patch("sas_backup.time.time", return_value=1008):
            with patch("sas_backup.subprocess.run", return_value=SimpleNamespace(stdout=json.dumps(self.state))) as run:
                self.assertEqual(read_backup()["percentage"], 45)
                call = run.call_args.args[0]
                self.assertIn("-oStrictHostKeyChecking=yes", call)
                self.assertEqual(call[-2:], ["tardis-sas-monitor@node.example", "progress"])
            with patch("sas_backup.subprocess.run", side_effect=subprocess.TimeoutExpired("ssh", 6)):
                paused = read_backup()
                self.assertEqual((paused["phase"], paused["percentage"], paused["stale"]), ("paused", 45, True))
            self.state.update(done=70)
            with patch("sas_backup.subprocess.run", return_value=SimpleNamespace(stdout=json.dumps(self.state))):
                self.assertEqual(read_backup()["percentage"], 70)

    def test_never_shows_100_until_verified_and_rejects_bogus_completion(self):
        self.state.update(done=100)
        self.assertEqual(snapshot(self.state, 1001)["percentage"], 99.9)
        self.state.update(phase="complete")
        self.assertEqual(snapshot(self.state, 1001)["percentage"], 100)
        self.state.update(done=99)
        with self.assertRaises(ValueError):
            snapshot(self.state, 1001)

    def test_disabled_is_read_only(self):
        (self.dir / "sas-backup.json").unlink()
        with patch.object(Path, "home", return_value=self.home), patch("sas_backup.subprocess.run") as run:
            self.assertEqual(read_backup(), {"phase": "disabled"})
            run.assert_not_called()

    def test_pause_and_resume_recalculate_existing_bytes(self):
        backup = runpy.run_path(str(WORKER))["backup"]
        g = backup.__globals__
        pairs = [(Path("/fixture/source1"),Path("/fixture/target1")),
                 (Path("/fixture/source2"),Path("/fixture/target2"))]
        def interrupted(pair, update):
            update(8)
            raise g["Paused"]()
        with patch.dict(g, mounted_pairs=lambda _: pairs, copy=interrupted,
                        inspect=lambda p: (50, 35)):
            backup({}, self.home)
        saved = json.loads((self.home / "progress.json").read_text())
        self.assertEqual((saved["phase"], saved["done"]), ("paused", 38))
        observed = []
        def simulated(pair, update):
            update(4)
            observed.append(json.loads((self.home / "progress.json").read_text())["done"])
        def inspected(pair, verify=False):
            return 50, (0 if verify else 34)
        with patch.dict(g, mounted_pairs=lambda _: pairs, copy=simulated, inspect=inspected):
            backup({}, self.home)
        self.assertEqual(observed, [36, 70])  # Restart recalculates, not 38 + 4.
        saved = json.loads((self.home / "progress.json").read_text())
        self.assertEqual((saved["phase"], saved["done"]), ("complete", 100))

    def test_checksum_dry_run_detects_empty_missing_file(self):
        mod = runpy.run_path(str(WORKER))
        pairs = (Path("/fixture/source"), Path("/fixture/target"))
        report = "Total file size: 99 bytes\nTotal transferred file size: 0 bytes\nNumber of regular files transferred: 1\n"
        with patch("subprocess.check_output", return_value=report) as run:
            with self.assertRaises(RuntimeError):
                mod["inspect"](pairs, verify=True)
        args = run.call_args.args[0]
        self.assertIn("--dry-run", args)
        self.assertIn("--checksum", args)
        self.assertNotIn("--delete", args)

    def test_wrong_mount_cannot_start_copy(self):
        backup = runpy.run_path(str(WORKER))["backup"]
        def missing(_):
            raise RuntimeError("missing mount")
        with patch.dict(backup.__globals__, mounted_pairs=missing), patch("subprocess.Popen") as proc:
            with self.assertRaises(RuntimeError):
                backup({}, self.home)
            proc.assert_not_called()
        self.assertEqual(json.loads((self.home / "progress.json").read_text())["phase"], "failed")


if __name__ == "__main__":
    unittest.main()
