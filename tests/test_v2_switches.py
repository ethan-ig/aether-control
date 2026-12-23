"""Mock Govee smoke test; never sends requests to a real outlet."""
import os
from unittest.mock import patch

os.environ["GOVEE_API_KEY"] = ""
import app as server
from govee import GoveeError

ORIGIN = "http://127.0.0.1:5000"

class FakeGovee:
    state = {"Server Rack": 1, "Aether": 1, "TV": 0, "Setup": 1}
    writes = []
    fail_after_write = False
    duplicate = False

    def get_devices(self):
        rows = [{"deviceName":name, "capabilities":[{"instance":"powerSwitch",
                 "type":"devices.capabilities.on_off"}]} for name in self.state]
        return rows + [rows[2]] if self.duplicate else rows

    def get_state(self, name):
        if self.fail_after_write and self.writes:
            raise GoveeError("test secret must never appear in response")
        return {"online":True,"power":self.state[name]}

    def set_power(self, name, on):
        self.writes.append((name,on))
        self.state[name] = int(on)


with patch.object(server, "govee", None), server.app.test_client() as client:
    assert client.get("/api/v2/switches",base_url=ORIGIN).status_code == 503

fake = FakeGovee()
with patch.object(server, "govee",fake), patch.object(server.log, "add"), server.app.test_client() as client:
    url = "/api/v2/switches"
    deny = client.get(url,base_url=ORIGIN,environ_overrides={"REMOTE_ADDR":"192.168.0.7"})
    assert deny.status_code == 403
    deny = client.get(url,base_url="http://untrusted.test")
    assert deny.status_code == 403
    rows = client.get(url, base_url=ORIGIN).json["switches"]
    assert sum(x["controllable"] for x in rows) == 2
    assert rows[2] == {"id":"tv","name":"TV","controllable":True,"on":False}
    def send(key, origin=ORIGIN, body=None):
        return client.post(url+"/"+key, base_url=ORIGIN, headers={"Origin":origin},
                           json={"previous":False,"on":True} if body is None else body)
    assert send("server-rack").status_code == 403
    assert send("aether").status_code == 403
    assert send("tv","http://fake.test").status_code == 403
    assert send("tv",body={"previous":False,"on":3}).status_code == 400
    fake.duplicate = True
    assert send("tv").status_code == 409
    fake.duplicate = False
    assert not fake.writes
    assert send("tv").json["confirmed"] is True
    assert send("tv").status_code == 409
    assert fake.writes == [("TV",True)]
    fake.writes.clear()
    fake.fail_after_write = True
    result = send("tv",body={"previous":True,"on":False})
    assert result.status_code == 502 and b"unconfirmed" in result.data
    assert b"test secret" not in result.data
    assert fake.writes == [("TV",False)]
print("PASS: mock status, unconfigured, local-only, protected outlets, duplicate names, stale state, confirmed write and no retry.")
