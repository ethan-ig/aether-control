"""Loopback panel adapter. Only calls the fixed, separately installed early unit."""
import os
import subprocess
from pathlib import Path

SYSTEMCTL = "/usr/bin/systemctl"
EARLY = "tardis-night-early.service"
TIMER_ON = "tardis-night-on.timer"
TIMER_OFF = "tardis-night-off.timer"


def properties(unit, *names):
    result = subprocess.run([SYSTEMCTL, "show", "--no-pager", *("-p" + p for p in names), unit],
                            text=True, capture_output=True, check=False, timeout=3,
                            env={**os.environ, "TZ": "America/New_York", "LC_ALL": "C"})
    return dict(line.split("=", 1) for line in result.stdout.splitlines() if "=" in line)


def snapshot():
    timers = {}
    for label, unit in (("wake", TIMER_ON), ("shutdown", TIMER_OFF)):
        info = properties(unit, "LoadState", "ActiveState", "NextElapseUSecRealtime")
        value = info.get("NextElapseUSecRealtime", "")
        timers[label] = {"armed": info.get("ActiveState") == "active",
                         "next": value[:72] if value not in {"", "0", "n/a"} else None}
    job = properties(EARLY, "LoadState", "ActiveState", "Result", "ExecMainExitTimestampMonotonic")
    installed = job.get("LoadState") == "loaded"
    busy = job.get("ActiveState") in {"activating", "active", "deactivating"}
    try:
        saved = Path("/run/tardis-night-ui/result").read_text().strip()
    except OSError:
        saved = ""
    result = ("running" if busy else "off-confirmed" if saved == "off-confirmed"
              else "not-confirmed" if saved in {"running", "not-confirmed"} else "idle")
    return {**timers, "installed": installed, "busy": busy, "result": result,
            "can_shutdown": installed and timers["wake"]["armed"] and bool(timers["wake"]["next"]) and not busy}


def start():
    subprocess.run(["/usr/bin/sudo", "-n", SYSTEMCTL, "--no-block", "start", EARLY],
                   text=True, capture_output=True, check=True, timeout=5)
