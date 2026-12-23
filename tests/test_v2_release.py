"""Test the real updater against a disposable local Git remote; no reboot or device calls."""
import importlib
import importlib.util
import os
import re
from pathlib import Path
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]


def git(path, *args):
    return subprocess.check_output(["git", "-C", path, *args], text=True).strip()


def load_app(pi):
    # Reload the code from disk as a reboot would, without stale version bytecode.
    importlib.invalidate_caches()
    spec = importlib.util.spec_from_file_location("fixture_aether", pi / "app.py")
    mod = importlib.util.module_from_spec(spec)
    exec(compile((pi / "app.py").read_bytes(), str(pi / "app.py"), "exec"), mod.__dict__)
    return mod


def main(old_ref, new_ref):
    old, new = [git(ROOT, "rev-parse", ref) for ref in [old_ref, new_ref]]
    def version(ref):
        return re.search(r'^APP_VERSION = "([^"]+)"', git(ROOT, "show", f"{ref}:app.py"), re.M).group(1)

    old_version, new_version = version(old), version(new)
    old_legacy = "templates/index.html" in git(ROOT, "ls-tree", "-r", "--name-only", old).splitlines()
    with tempfile.TemporaryDirectory() as work:
        remote = Path(work) / "remote"
        pi = Path(work) / "pi"
        git(ROOT, "clone", "-q", "--bare", "--no-local", str(ROOT), str(remote))
        git(remote, "update-ref", "refs/heads/main", new)
        git(ROOT, "clone", "-q", "--branch", "main", str(remote), str(pi))
        git(pi, "reset", "-q", "--hard", old)
        environment = b"DOTENV_TEST_SENTINEL=keep-me\n"
        (pi / ".env").write_bytes(environment)

        sys.path.insert(0, str(pi))
        os.environ["GOVEE_API_KEY"] = ""
        os.environ["PYTHONDONTWRITEBYTECODE"] = "1"
        sys.dont_write_bytecode = True
        before = load_app(pi)
        reboot_calls = []
        before._schedule_reboot = lambda: reboot_calls.append("install")
        before.log.add("info", "SmokeTest", "persisted event")
        client = before.app.test_client()
        assert client.get("/").status_code == 200
        status = client.get("/api/update/status").json
        assert status["available"] and not status["dirty"], status
        assert status["local_version"] == old_version and status["remote_version"] == new_version, status
        reply = client.post("/api/update/install")
        assert reply.status_code == 200 and reply.json["changed"] and reply.json["after"] == new, reply.json
        assert reboot_calls == ["install"]
        assert (pi / ".env").read_bytes() == environment

        after = load_app(pi)
        after._schedule_reboot = lambda: reboot_calls.append("rollback")
        client = after.app.test_client()
        assert client.get("/api/health").json["version"] == new_version
        home = client.get("/")
        assert home.status_code == 200 and b"Rack overview" in home.data
        assert b'id="update-dialog"' in home.data and b"Software updates" in home.data
        legacy = client.get("/legacy?update=1")
        assert legacy.status_code == 302 and legacy.headers["Location"] == "/?update=1"
        assert client.get("/static/js/features.js").status_code == 404
        assert not (pi / "templates" / "index.html").exists()
        assert client.get("/v2").data == home.data
        assert client.post("/v2").status_code == 405
        assert client.get("/api/update/status").json["rollback_available"]
        assert any(row["message"] == "persisted event" for row in after.log.recent())

        reply = client.post("/api/update/rollback")
        assert reply.status_code == 200 and reply.json["to"] == old, reply.json
        assert reboot_calls == ["install", "rollback"]
        assert (pi / ".env").read_bytes() == environment
        rolled_back = load_app(pi)
        assert rolled_back.app.test_client().get("/api/health").json["version"] == old_version
        assert client.get("/").status_code == 200
        assert (pi / "templates" / "index.html").is_file() == old_legacy
        assert any(row["message"] == "persisted event" for row in rolled_back.log.recent())
    print("PASS: update discovery, install, route and dashboard, rollback, .env and SQLite persistence.")


if __name__ == "__main__":
    main(*sys.argv[1:])
