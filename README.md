# Aether Control v1.1

A 7-inch Raspberry Pi touchscreen control plane with an original Xbox-360-era-inspired dashboard style.

## v1 features

- Touch-first 3-page UI: **Home → Logs → System**
- Swipe left/right between pages
- Live Govee state polling every 6 seconds
- Power tiles for:
  - Server Rack
  - Aether
  - TV
  - Setup
- OFF confirmation, with extra warning text for Server Rack and Aether
- Rack temperature + humidity tile from `3 rack inside`
- SQLite event history for controller actions and state changes
- Raspberry Pi CPU, RAM, disk, uptime, internet, and Govee status
- Fullscreen Chromium kiosk launcher
- Optional systemd service installer

## Install over your existing project

This package does **not** contain a `.env`, so it will not overwrite your API key.

From the Raspberry Pi:

```bash
cd ~
# Copy/extract this package so its contents are in ~/aether-control
cd ~/aether-control
./install.sh
```

If you already created `.venv`, `install.sh` is safe to run again.

Make sure your `.env` contains:

```env
GOVEE_API_KEY=your-key
SERVER_RACK_DEVICE_NAME=Server Rack
AETHER_DEVICE_NAME=Aether
TV_DEVICE_NAME=TV
SETUP_DEVICE_NAME=Setup
RACK_TEMP_DEVICE_NAME=3 rack inside
RACK_TEMP_UNIT=F
AETHER_BIND=127.0.0.1
AETHER_PORT=5000
```

## First test

Terminal 1:

```bash
cd ~/aether-control
./start.sh
```

Terminal 2:

```bash
cd ~/aether-control
./kiosk.sh
```

For development, open `http://127.0.0.1:5000` in Chromium instead of kiosk mode.

## Start backend automatically

After v1 works normally:

```bash
cd ~/aether-control
./install-service.sh
```

Check it with:

```bash
sudo systemctl status aether-control
journalctl -u aether-control -f
```

`install-service.sh` starts only the backend. Kiosk auto-launch can be added after the UI has been verified on the actual touchscreen/Desktop session.

## Safety behavior

Aether Control v1 uses the Govee smart plug as a direct power switch. Turning **off** Server Rack or Aether cuts outlet power immediately after confirmation. v1 does not yet perform an OS/iDRAC graceful shutdown first.

That smarter shutdown chain belongs in the next server-control integration.


## v1.1
- Automatic dark mode from 8:00 PM through 6:59 AM (controller local time).
- National Weather Service active alert overlay. Severe weather can take over the touchscreen for across-the-room visibility.
- Alert details and per-session dismissal. New alert IDs will display even after a previous alert was dismissed.

### Weather warning setup
Add the Raspberry Pi's location to `.env`:

```env
NWS_LAT=YOUR_LATITUDE
NWS_LON=YOUR_LONGITUDE
```

Restart `aether-control.service` after changing `.env`.

## Aether Control 2.0 preview
Open `panels/Aether-Control-v2-Preview.html` in a browser, or run the app in a
test checkout and visit `/` or `/v2`. The original dashboard is still at
`/legacy`; v2 System → Open updater opens the same Update and Rollback panel. The standalone HTML is deliberately offline. The local `/v2` app can use the
Govee adapter as described below; its rack and service controls remain simulated.

The new layout is built for 800×480: rack overview, service controls, event
history, and diagnostics. The simulated VM is observed running before the world
is ready; a lost rack connection locks controls until a fresh snapshot returns.
System displays an explicit label for the disabled updater preview.

Next integration: wire real read-only status behind the v2 views, use the
existing update flow rather than adding a second one, then test a fixed,
disposable guest before enabling real service controls. No smart-plug power
cuts are connected to the new interface.

### Switches and navigation
Use horizontal swipe, the left/right buttons, or arrow keys to move through
Rack → Services → Switches → Activity → System. The standalone HTML simulates
Govee outlets; it never makes device requests. Inside the local app (open
`http://127.0.0.1:5000/v2` from the Pi browser), Switches uses the existing
`GOVEE_API_KEY` in the Pi checkout's `.env`, loaded by the app or systemd.
No copy or new key is needed. Credentials are never sent to the browser.

Server Rack and Aether show status only to prevent cutting compute power.
TV and Setup require a tap plus confirmation; only a fresh matching Govee
reading counts as success. If confirmation is lost, refresh to check before
sending another request. The app doesn't retry on its own.

Run the Govee fixture test with `PYTHONPATH=. python tests/test_v2_switches.py`.
It never uses a Govee key or a real outlet. This release only becomes active on the Pi after you choose **Install update**.

On a Pi already running 1.5, use the existing **Update → Install update** tile.
After the Pi reboots, the kiosk opens v2. To revert, use **System → Open
updater → Rollback**. Existing settings and logs stay on disk. Rack and
Minecraft views are still simulated; only Switches uses configured Govee hardware.

### 2.0-preview.2: touchscreen navigation
The panel uses the same pointer event family as the original app, so left/right
swipe also works when the Pi browser presents a touchscreen as mouse-like
input. A drag must not activate the button it began on. The arrows remain an
alternative. **System → Rotate 180°** flips only this panel and remembers the
choice in the kiosk browser; swipes follow the displayed direction. Use the
Pi's desktop display settings if the whole desktop is inverted.
