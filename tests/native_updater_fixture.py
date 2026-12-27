"""Loopback-only browser fixture. Never fetches GitHub or reboots."""
import os
os.environ["GOVEE_API_KEY"] = ""
from flask import jsonify
from werkzeug.serving import make_server
from app import app

calls = {"install": 0, "rollback": 0}

def status():
    return jsonify(ok=True, available=True, rollback_available=True, dirty=False,
                   local_version="2.0-preview.3", remote_version="2.0-preview.4",
                   commits=[{"subject": "Fixture update only"}])

def install():
    calls["install"] += 1
    return jsonify(ok=True, reboot_scheduled=False)

def rollback():
    calls["rollback"] += 1
    return jsonify(ok=True, reboot_scheduled=True)

app.view_functions["update_status"] = status
app.view_functions["update_install"] = install
app.view_functions["update_rollback"] = rollback
def rack_health():
    return jsonify(ok=True, controller={"cpu": 14, "memory": 34, "disk": 28},
                   overworld={"state": "online", "cpu": 24, "memory": 52, "disk": 61,
                              "storage": [{"name": "Media volume", "used": 96}]},
                   events=[])

app.view_functions["v2_rack_health"] = rack_health
calls["night"] = 0
app.view_functions["night_shift_status"] = lambda: jsonify(ok=True,
    wake={"armed": True, "next": "Sun 2026-12-27 08:00:00 EST"},
    shutdown={"armed": True, "next": "Sat 2026-12-26 23:00:00 EST"},
    installed=True, busy=False, result="idle", can_shutdown=True)
def fake_early():
    calls["night"] += 1
    return jsonify(ok=True), 202
app.view_functions["night_shift_shutdown"] = fake_early

app.add_url_rule("/fixture-calls", view_func=lambda: jsonify(calls))
server = make_server("127.0.0.1", 0, app)
print(f"http://127.0.0.1:{server.server_port}/", flush=True)
server.serve_forever()
