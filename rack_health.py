"""Read-only, opt-in Proxmox telemetry for the localhost dashboard."""
import math
import os
import re
from urllib.parse import urlsplit

import requests


def percentage(used, total):
    if (type(used) not in (int, float) or type(total) not in (int, float)
            or not total > 0 or not 0 <= used <= total):
        return None
    result = 100 * (used / total)
    return round(result, 1) if math.isfinite(result) else None


def overworld_snapshot():
    root = os.getenv("AETHER_PVE_URL", "").strip()
    node = os.getenv("AETHER_PVE_NODE", "").strip()
    token = os.getenv("AETHER_PVE_TOKEN", "").strip()
    if not any((root, node, token)):
        return {"state": "unconfigured"}
    try:
        url = urlsplit(root)
        if (url.scheme != "https" or not url.hostname or url.username or url.password
                or url.path not in ("", "/") or url.query or url.fragment
                or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.-]*", node) or not token):
            return {"state": "configuration_error"}
    except ValueError:
        return {"state": "configuration_error"}

    def read(suffix):
        response = requests.get(
            root.rstrip("/") + "/api2/json/nodes/" + node + suffix,
            headers={"Authorization": "PVEAPIToken=" + token},
            timeout=(1.5, 2), allow_redirects=False,
            verify=os.getenv("AETHER_PVE_CA") or True,
        )
        if response.status_code != 200:
            raise ValueError("Unexpected Proxmox response")
        return response.json()["data"]

    try:
        status = read("/status")
        memory = status.get("memory") or {}
        disk = status.get("rootfs") or {}
        cpu = percentage(status.get("cpu"), 1)
        ram = percentage(memory.get("used"), memory.get("total"))
        boot = percentage(disk.get("used"), disk.get("total"))
    except (requests.RequestException, TypeError, ValueError, KeyError, AttributeError):
        return {"state": "unreachable"}
    names = list(dict.fromkeys(os.getenv("AETHER_PVE_STORAGES", "").split()))[:12]
    storage, storage_error = [], False
    if names:
        try:
            by_name = {entry["storage"]: entry for entry in read("/storage")}
            for name in names:
                entry = by_name.get(name) or {}
                storage.append({"name": name, "used": percentage(entry.get("used"), entry.get("total"))
                                if entry.get("active") else None})
        except (requests.RequestException, TypeError, ValueError, KeyError, AttributeError):
            storage_error = True
    return {"state": "online", "cpu": cpu, "memory": ram, "disk": boot,
            "storage": storage, "storage_error": storage_error}
