# Aether Control 2.0 Preview

A touchscreen dashboard for the Raspberry Pi rack, designed around 800×480.
Swipe or use the arrows to move through Rack, Services, Switches, Activity
and System.

- From the current build, open **System → Software updates** and confirm
  **Install update** when ready to reboot the Pi. **Rollback** uses the same
  existing Git updater and also reboots the Pi. The prior 2.0 build called
  this button **Open updater**. Older bookmarks to the old updater redirect
  to the new dialog without loading the old dashboard.
- **System → Rotate 180°** flips just the dashboard and keeps swipes aligned
  to the displayed direction. Use the Pi's display settings if the whole
  desktop is inverted.
- Switches uses the existing `GOVEE_API_KEY` in the Pi checkout's `.env`.
  No copy or new key is needed. Server Rack and Aether are read-only.
  TV and Setup require confirmation. If an outlet change is unconfirmed,
  refresh the state instead of retrying blindly.
- Rack, Minecraft, and USB controls are simulated. The standalone HTML can
  be opened offline; it does not call Govee or the updater.

For first-time setup, clone the repo into `~/aether-control`, copy
`.env.example` to `.env` and configure it on the Pi, then run `./install.sh`.
Launch `./start.sh` and `./kiosk.sh`, or use `./install-service.sh` for the
backend service. Leave the backend on loopback and open
`http://127.0.0.1:5000/` from the Pi. Updating preserves `.env` and the event
database.

## Tests

- `PYTHONPATH=. python tests/test_v2_switches.py` checks mocked Govee behavior.
- `python tests/test_v2_release.py <previous-commit> <candidate-commit>`
  tests discovery, install and rollback with disposable Git copies. It
  intercepts reboots and does not contact the Pi.
- `sh tests/run_qt_v2.sh` tests browser interactions in the standalone panel
  at 800×480 and 1024×600 on the QtWebEngine bench.
- `PYTHON=python3 sh tests/run_qt_native_updater.sh` exercises the native
  updater against a mock API on loopback (same QtWebEngine bench).
