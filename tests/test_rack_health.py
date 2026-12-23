"""Exercise read-only telemetry without any live calls or credentials."""
import os
import unittest
from unittest.mock import Mock, patch

from app import app
from rack_health import overworld_snapshot, percentage


class RackHealthTest(unittest.TestCase):
    @patch.dict(os.environ, {}, clear=True)
    def test_unconfigured_and_invalid(self):
        self.assertEqual(overworld_snapshot()["state"], "unconfigured")
        os.environ.update(AETHER_PVE_URL="http://fixture.invalid", AETHER_PVE_TOKEN="fake", AETHER_PVE_NODE="overworld")
        with patch("rack_health.requests.get") as get:
            self.assertEqual(overworld_snapshot()["state"], "configuration_error")
            get.assert_not_called()

    @patch.dict(os.environ, {
        "AETHER_PVE_URL": "https://fixture.invalid:8006",
        "AETHER_PVE_NODE": "overworld",
        "AETHER_PVE_TOKEN": "fixture@pve!rack=dummy",
        "AETHER_PVE_CA": "/dummy.pem",
        "AETHER_PVE_STORAGES": "media backup",
    }, clear=True)
    @patch("rack_health.requests.get")
    def test_live_read_projection(self, get):
        get.side_effect = [
            Mock(status_code=200, json=lambda: {"data": {"cpu": .24, "memory": {"used": 32, "total": 64},
                                                        "rootfs": {"used": 25, "total": 100}}}),
            Mock(status_code=200, json=lambda: {"data": [
                {"storage": "media", "active": 1, "used": 97, "total": 100},
                {"storage": "backup", "active": 0, "used": 10, "total": 100},
                {"storage": "other", "active": 0},
            ]}),
        ]
        self.assertEqual(overworld_snapshot(),
                         {"state": "online", "cpu": 24., "memory": 50., "disk": 25.,
                          "storage": [{"name": "media", "used": 97.}, {"name": "backup", "used": None}],
                          "storage_error": False})
        self.assertEqual(get.call_args_list[0].args[0], "https://fixture.invalid:8006/api2/json/nodes/overworld/status")
        self.assertFalse(get.call_args.kwargs["allow_redirects"])
        self.assertEqual(get.call_args.kwargs["verify"], "/dummy.pem")
        self.assertEqual(percentage(1, 0), None)

    def test_local_endpoint(self):
        with app.test_client() as client:
            self.assertEqual(client.get("/api/v2/rack-health", headers={"Host": "other.invalid"}).status_code, 403)
            with patch("app.overworld_snapshot", return_value={"state": "unconfigured"}), patch(
                "app._system_payload", return_value={"cpu": 4, "memory": 12, "disk": 25, "hostname": "private"},
            ):
                result = client.get("/api/v2/rack-health")
                self.assertEqual(result.headers["Cache-Control"], "no-store")
                self.assertEqual(result.json["controller"], {"cpu": 4, "memory": 12, "disk": 25})
                self.assertEqual(client.post("/api/v2/rack-health").status_code, 405)


if __name__ == "__main__":
    unittest.main()
