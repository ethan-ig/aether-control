"""Read-only telemetry for the current TARDIS migration."""
import json
import re
import subprocess
import time
from pathlib import Path

COPY = re.compile(r"^rsync\s+([0-9][0-9,]*)\s+\d+%")
COMPARE = re.compile(r"^Comparing\s+(\d+(?:\.\d+)?)%")
UNIT = "tardis-recover.service"
INVOCATION = re.compile(r"[a-f0-9]{32}")
VERIFIED = "VERIFY OK. Both disks preserved. No formatting or erase requested."


def current_entries(journal):
    # The restricted reader returns a single boot, oldest to newest, from UNIT.
    # Keep samples separated by activation; a late entry for an old activation
    # must not switch the dial back or count as the new activation's success.
    runs = {}
    latest = None
    for line in journal.splitlines():
        try:
            row = json.loads(line)
            message = row["MESSAGE"]
            at = int(row["__REALTIME_TIMESTAMP"]) / 1_000_000
            monotonic = int(row.get("__MONOTONIC_TIMESTAMP", row["__REALTIME_TIMESTAMP"])) / 1_000_000
            if not isinstance(message, str):
                continue
        except (ValueError, KeyError, TypeError):
            continue
        unit = row.get("_SYSTEMD_UNIT")
        if unit not in (None, UNIT) and row.get("UNIT") != UNIT:
            continue
        invocation = row.get("_SYSTEMD_INVOCATION_ID") if unit in (None, UNIT) else None
        if not invocation and row.get("UNIT") == UNIT:
            invocation = row.get("INVOCATION_ID")
        if invocation is not None:
            if not isinstance(invocation, str) or not INVOCATION.fullmatch(invocation):
                continue
            if invocation not in runs:
                latest = invocation
                runs[invocation] = []
        elif (latest is not None and row.get("UNIT") == UNIT
              and message.startswith(UNIT + ":")):
            # Some systemd terminal status lines have no invocation identifier.
            # They can describe failure but are not wrapper progress/success.
            invocation = latest
        else:
            continue
        runs[invocation].append((row, message, at, monotonic))
    return latest, runs.get(latest, ())


def summarize(journal, now, total, offset, invocation_id):
    active_run, entries = current_entries(journal)
    baseline = offset if active_run == invocation_id else None
    phase = "waiting"
    points = []
    verification = None
    last_activity = None
    finished_at = None
    failed = False
    for row, message, at, monotonic in entries:
        last_activity = at
        if message == VERIFIED:
            phase, finished_at = "complete", at
        if phase == "complete":
            continue
        if (row.get("UNIT_RESULT") not in (None, "success")
                or re.search(r"^tardis-recover\.service: (Failed with result|Main process exited.*status=[1-9]|Deactivated successfully)", message)
                or re.match(r"^(Traceback \(most recent|(?:COPY|VERIFY) (?:FAIL|ERROR)\b|ERROR\b)", message)):
            failed = True
        if message.startswith("Starting full byte comparison"):
            phase = "verifying"
        if match := COMPARE.match(message):
            phase = "verifying"
            verification = min(99.9, max(0, float(match[1])))
        if phase != "verifying" and (match := COPY.match(message)):
            count = int(match[1].replace(",", ""))
            if points and count < points[-1][1]:
                points.clear()  # Do not compute speed across a counter reset.
            points.append((monotonic, count, at))
            phase = "copying"

    run_bytes = points[-1][1] if points else None
    transferred = min(total, baseline + (run_bytes or 0)) if baseline is not None else None
    pct = min(99.9, 100 * transferred / total) if transferred is not None else None
    speed = eta = None
    stale = last_activity is None or now - last_activity > 95
    if phase == "copying":
        end, latest, last_sample = points[-1]
        stale = now - last_sample > 95
        window = [p for p in points if 0 <= end - p[0] <= 300]
        dt = end - window[0][0]
        if dt >= 45 and not stale:
            speed = max(0, (latest - window[0][1]) / dt)
            if speed > 0 and transferred is not None and transferred < total:
                eta = (total - transferred) / speed
    if phase == "verifying":
        pct, transferred = verification, None
    if phase == "complete":
        pct, transferred, stale = 100, total, False
    if failed and phase != "complete":
        phase, stale, speed, eta = "failed", False, None, None
    return dict(phase=phase, stale=stale, percentage=pct, copied_bytes=transferred,
                total_bytes=total, bytes_per_second=speed, eta_seconds=eta,
                run_bytes=run_bytes if phase == "copying" and baseline is None else None,
                completed_seconds_ago=max(0, now - finished_at) if finished_at is not None else None)


def read_progress():
    keydir = Path.home() / ".ssh"
    key = keydir / "tardis-migration"
    known = keydir / "tardis-migration-known_hosts"
    config = Path.home() / ".config" / "aether-control" / "migration.json"
    if not config.is_file():
        return {"phase": "disabled"}
    try:
        settings = json.loads(config.read_text(encoding="utf-8"))
        host = settings["host"]
        total, offset, invocation = (settings[k] for k in ("total_bytes", "resume_bytes", "invocation"))
        if (not re.fullmatch(r"[a-zA-Z0-9][a-zA-Z0-9.-]{0,252}", host)
                or not INVOCATION.fullmatch(invocation)
                or type(total) is not int or type(offset) is not int or not 0 <= offset < total):
            raise ValueError("Invalid migration configuration")
        result = subprocess.run(
            ["/usr/bin/ssh", "-F", "/dev/null", "-T", "-i", str(key),
             "-o", "IdentitiesOnly=yes", "-o", "BatchMode=yes",
             "-o", "StrictHostKeyChecking=yes", "-o", f"UserKnownHostsFile={known}",
             "-o", "GlobalKnownHostsFile=/dev/null", "-o", "HostKeyAlgorithms=ssh-ed25519",
             "-o", "ConnectTimeout=4", f"tardis-monitor@{host}", "progress"],
            capture_output=True, text=True, timeout=6, check=True,
        )
        return summarize(result.stdout, time.time(), total, offset, invocation)
    except (OSError, subprocess.SubprocessError, ValueError, KeyError, TypeError):
        return {"phase": "unavailable", "stale": True}
