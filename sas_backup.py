"""On the Pi, read and retain the last SAS backup checkpoint."""
import json
import re
import subprocess
import tempfile
import time
from pathlib import Path

PHASES = {"scanning", "copying", "paused", "verifying", "complete", "failed"}
ACTIVE = {"scanning", "copying", "verifying"}


def snapshot(raw, now, offline=False):
    phase, done, total, at = (raw[k] for k in ("phase", "done", "total", "at"))
    if (phase not in PHASES or not all(type(x) is int for x in (done, total, at))
            or not 0 <= done <= total or not 0 < at <= now + 120 or
            (phase == "complete" and done != total)):
        raise ValueError("Invalid backup checkpoint")
    # A metadata/verification pass can take a while with no new log output.
    # Report a pause on reachability loss or an explicitly stopped job, not a quiet scan.
    stale = offline and phase != "complete"
    if stale and phase in ACTIVE:
        phase = "paused"
    pct = 100 if phase == "complete" else min(99.9, 100 * done / total) if total else None
    return dict(phase=phase, percentage=pct, copied_bytes=done, total_bytes=total,
                stale=stale, completed_seconds_ago=max(0, now - at) if phase == "complete" else None,
                kind="sas")


def read_backup():
    home = Path.home()
    config = home / ".config/aether-control/sas-backup.json"
    cached = config.with_name("sas-backup-last.json")
    if not config.is_file():
        return {"phase": "disabled"}
    now = time.time()
    try:
        host = json.loads(config.read_text())["host"]
        if not isinstance(host, str) or not re.fullmatch(r"[a-zA-Z0-9][a-zA-Z0-9.-]{0,252}", host):
            raise ValueError("Invalid backup host")
    except (OSError, ValueError, TypeError, KeyError):
        return {"phase": "unavailable", "kind": "sas"}
    try:
        result = subprocess.run(
            ["/usr/bin/ssh", "-F", "/dev/null", "-T", "-i", str(home / ".ssh/tardis-sas-monitor"),
             "-oIdentitiesOnly=yes", "-oBatchMode=yes", "-oStrictHostKeyChecking=yes",
             f"-oUserKnownHostsFile={home / '.ssh/tardis-migration-known_hosts'}",
             "-oGlobalKnownHostsFile=/dev/null", "-oHostKeyAlgorithms=ssh-ed25519",
             "-oConnectTimeout=4", f"tardis-sas-monitor@{host}", "progress"],
            capture_output=True, text=True, timeout=6, check=True)
        raw = json.loads(result.stdout)
        if raw == {"phase": "idle"}:
            return {"phase": "waiting", "kind": "sas"}
        report = snapshot(raw, now)
        try:
            data = json.dumps({"host": host, "report": {k: raw[k] for k in ("phase", "done", "total", "at")}})
            if not cached.exists() or cached.read_text() != data:
                temp = None
                try:
                    with tempfile.NamedTemporaryFile(dir=cached.parent, mode="w", delete=False) as f:
                        temp = Path(f.name)
                        f.write(data)
                    temp.replace(cached)
                finally:
                    if temp is not None:
                        temp.unlink(missing_ok=True)
        except OSError:
            pass  # A read-only Pi should still show live data.
        return report
    except (OSError, subprocess.SubprocessError, ValueError, TypeError, KeyError):
        try:
            saved = json.loads(cached.read_text())
            if saved["host"] == host:
                return snapshot(saved["report"], now, offline=True)
        except (OSError, ValueError, TypeError, KeyError):
            pass
        return {"phase": "unavailable", "kind": "sas"}
