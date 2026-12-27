#!/usr/bin/python3
"""Opt-in two-source backup. Never removes files, formats disks or controls power."""
import fcntl
import json
import os
from pathlib import Path
import re
import signal
import stat
import subprocess
import tempfile
import time

CONFIG = Path("/etc/tardis-sas-backup.json")
STATE = Path("/var/lib/tardis-sas-backup")
RSYNC = "/usr/bin/rsync"
FLAGS = ("-rtx", "--whole-file", "--no-inc-recursive")
ENV = {**os.environ, "LC_ALL": "C"}
IDENT = re.compile(r"[A-Za-z0-9][A-Za-z0-9_.:/-]{0,199}")
STAMP = re.compile(r"^\s*([\d,]+)\s+\d+%")
FILE_COUNT = re.compile(r"^Number of regular files transferred:\s+([\d,]+)$", re.M)
STATS = re.compile(r"^Total (file|transferred file) size:\s+([\d,]+) bytes$", re.M)


class Paused(Exception):
    pass


def stable_dir(spec):
    path = Path(spec["path"])
    ident = spec["id"]
    if (not isinstance(ident, str) or not IDENT.fullmatch(ident) or
            not path.is_absolute() or path == Path("/") or path.resolve(strict=True) != path):
        raise ValueError("Expected a real, absolute mountpoint and a filesystem ID")
    result = subprocess.check_output(
        ["/usr/bin/findmnt", "--json", "--mountpoint", str(path),
         "--submounts", "--output", "TARGET,SOURCE,UUID"], text=True, timeout=10, env=ENV)
    mounts = json.loads(result)["filesystems"]
    if (len(mounts) != 1 or mounts[0].get("target") != str(path) or
            mounts[0].get("children") or ident not in (mounts[0].get("uuid"), mounts[0].get("source"))):
        raise RuntimeError("Wrong filesystem, missing mount, or nested mount")
    return path


def mounted_pairs(config):
    if len(config["sources"]) != 2:
        raise ValueError("Configure two separate source mounts")
    sources = [stable_dir(s) for s in config["sources"]]
    sas = stable_dir(config["destination"])
    if len({p.stat().st_dev for p in [*sources, sas]}) != 3:
        raise ValueError("Sources and destination must be three different filesystems")
    pairs = []
    for source, name in zip(sources, ("hdd-1", "hdd-2")):
        target = sas / name
        meta = target.lstat()  # Must be intentionally created by the administrator.
        if not stat.S_ISDIR(meta.st_mode) or meta.st_dev != sas.stat().st_dev:
            raise ValueError("Destination subfolder is not a real directory on the SAS filesystem")
        pairs.append((source, target))
    return pairs


def command(pair, *options):
    return [RSYNC, *FLAGS, *options, "--", *(str(p) + "/" for p in pair)]


def inspect(pair, verify=False):
    opts = ["--dry-run", "--stats"]
    if verify:
        opts.append("--checksum")
    output = subprocess.check_output(command(pair, *opts), text=True, env=ENV)
    data = {k: int(v.replace(",", "")) for k, v in STATS.findall(output)}
    total, remaining = data["file"], data["transferred file"]
    if not 0 <= remaining <= total:
        raise ValueError("Invalid rsync inventory")
    if verify:
        count = FILE_COUNT.search(output)
        if not count or int(count[1].replace(",", "")):
            raise RuntimeError("At least one file still needs copying")
    return total, remaining


def copy(pair, update):
    proc = subprocess.Popen(command(pair, "--info=progress2", "--outbuf=L"),
                            stdout=subprocess.PIPE, text=True, errors="replace", env=ENV)
    try:
        last = -60.0
        assert proc.stdout is not None
        for line in proc.stdout:
            if (m := STAMP.match(line)) and time.monotonic() - last >= 10:
                update(int(m[1].replace(",", "")))
                last = time.monotonic()
        if proc.wait():
            raise RuntimeError("rsync did not finish cleanly")
    except BaseException:
        if proc.poll() is None:
            proc.send_signal(signal.SIGINT)
            proc.wait()  # Let rsync remove its temporary file; do not force termination.
        raise
    finally:
        proc.stdout.close()


def write_state(folder, phase, done, total):
    with tempfile.NamedTemporaryFile(dir=folder, mode="w", delete=False) as f:
        tmp = Path(f.name)
    try:
        with tmp.open("w") as f:
            json.dump(dict(phase=phase, done=done, total=total, at=int(time.time())), f)
            f.flush()
            os.fsync(f.fileno())
        tmp.chmod(0o644)  # Contains four scalars only; the SSH reader needs no sudo.
        tmp.replace(folder / "progress.json")
    finally:
        tmp.unlink(missing_ok=True)


def backup(config, folder):
    done = total = 0
    try:
        previous = json.loads((folder / "progress.json").read_text())
        if previous["phase"] in ("copying", "scanning", "verifying", "paused", "failed"):
            done, total = previous["done"], previous["total"]
    except (OSError, ValueError, KeyError, TypeError):
        pass

    def report(phase):
        write_state(folder, phase, done, total)

    try:
        report("scanning")
        pairs = mounted_pairs(config)
        plans = [inspect(pair) for pair in pairs]
        total = sum(size for size, _ in plans)
        # Ask rsync what it will skip on this actual resume. Never sum counters
        # from different runs; interrupted files can be sent a second time.
        done = sum(size - remaining for size, remaining in plans)
        report("copying")
        for pair, (_, remaining) in zip(pairs, plans):
            if mounted_pairs(config) != pairs:
                raise RuntimeError("Mounts changed during the job")
            start = done

            def update(count):
                nonlocal done
                done = start + min(remaining, count)
                report("copying")

            # Empty files and directories can still need creation.
            copy(pair, update)
            done = start + remaining
            report("copying")
        report("verifying")
        if mounted_pairs(config) != pairs:
            raise RuntimeError("Mounts changed before verification")
        checked = [inspect(pair, verify=True) for pair in pairs]
        if checked != [(size, 0) for size, _ in plans]:
            raise RuntimeError("Source changed or destination differs; verification failed")
        report("complete")
    except Paused:
        report("paused")
    except BaseException:
        report("failed")
        raise


def pause(_sig, _frame):
    # A second stop signal must not interrupt rsync's cleanup.
    signal.signal(signal.SIGTERM, signal.SIG_IGN)
    signal.signal(signal.SIGINT, signal.SIG_IGN)
    raise Paused()


def main():
    if os.geteuid() != 0:
        raise SystemExit("Run through the Proxmox backup service")
    meta = CONFIG.lstat()
    if not stat.S_ISREG(meta.st_mode) or meta.st_uid != 0 or meta.st_mode & 0o022:
        raise SystemExit("Backup config is not protected")
    with (STATE / "lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        signal.signal(signal.SIGTERM, pause)
        signal.signal(signal.SIGINT, pause)
        backup(json.loads(CONFIG.read_text()), STATE)


if __name__ == "__main__":
    main()
