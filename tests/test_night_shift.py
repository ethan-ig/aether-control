import unittest
from unittest.mock import patch
from app import app


class NightShiftTest(unittest.TestCase):
    def setUp(self):
        self.client = app.test_client()
        self.post_path = "/api/v2/night-shift/shutdown"
        self.body = {"confirm": "graceful-shutdown-tardis"}
        self.origin = {"Origin": "http://localhost"}

    @patch("night_shift.start")
    @patch("night_shift.snapshot", return_value={"can_shutdown": True})
    def test_requires_local_origin_and_confirmation(self, snapshot, start):
        post = self.client.post
        self.assertEqual(post(self.post_path, headers=self.origin, json=self.body,
                              environ_overrides={"REMOTE_ADDR": "192.0.2.10"}).status_code, 403)
        self.assertEqual(post(self.post_path, json=self.body).status_code, 403)
        self.assertEqual(post(self.post_path, headers=self.origin, json={}).status_code, 400)
        start.assert_not_called()
        self.assertEqual(post(self.post_path, headers=self.origin, json=self.body).status_code, 202)
        start.assert_called_once()

    @patch("night_shift.start")
    @patch("night_shift.snapshot", return_value={"can_shutdown": False})
    def test_unarmed_wake_blocks_request(self, snapshot, start):
        self.assertEqual(self.client.post(self.post_path, headers=self.origin,
                                          json=self.body).status_code, 409)
        start.assert_not_called()


if __name__ == "__main__":
    unittest.main()
