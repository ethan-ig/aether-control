#!/usr/bin/python3
"""Allow only the fixed early command in an existing Night Shift installation."""
import os
from pathlib import Path
import subprocess
import tempfile

if os.geteuid() != 0 or os.uname().nodename.split(".")[0] != "tardis":
    raise SystemExit("Run as root on TARDIS.")

def change(path, before, after):
    data = path.read_text()
    if data.count(before) == 1 and after not in data:
        return data.replace(before, after, 1)
    if data.count(after) == 1:
        return data
    raise SystemExit(f"Unexpected contents at {path}; nothing changed.")

host = Path("/usr/local/sbin/tardis-night-host")
ssh = Path("/usr/local/sbin/tardis-night-ssh")
rule = Path("/etc/sudoers.d/tardis-night")
guarded = change(host, '{"status", "morning", "night", "cut-ready"}',
                      '{"status", "morning", "night", "cut-ready", "early"}')
assert 'elif action in {"night", "cut-ready"}:' in guarded
assert '''        quiet()
        guests_quiet()
        clock_gate(action)
''' in guarded
dispatch = change(ssh, "status|morning|night|cut-ready)", "status|morning|night|cut-ready|early)")
policy = change(rule, "/usr/local/sbin/tardis-night-host cut-ready",
                      "/usr/local/sbin/tardis-night-host cut-ready, /usr/local/sbin/tardis-night-host early")
compile(guarded, str(host), "exec")
staged = []
try:
    for path, contents, mode in ((host, guarded, 0o755), (ssh, dispatch, 0o755), (rule, policy, 0o440)):
        fd, name = tempfile.mkstemp(dir=path.parent, prefix="night-early-")
        staged.append((name, path))
        with os.fdopen(fd, "w") as sink:
            sink.write(contents)
            os.fchmod(sink.fileno(), mode)
    subprocess.run(["/bin/sh", "-n", staged[1][0]], check=True)
    subprocess.run(["/usr/sbin/visudo", "-cf", staged[2][0]], check=True)
    for name, path in staged:  # Installs the permission last.
        os.replace(name, path)
finally:
    for name, _ in staged:
        Path(name).unlink(missing_ok=True)
print("TARDIS early command installed. No power action taken.")
