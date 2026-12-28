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
- **Rack** opens to the purple overall health gauge. **View health
  details** shows the Pi and Overworld status, CPU, memory, boot disk and
  selected Proxmox storages. The worst check sets the health band; missing
  data does not count as healthy. Disk warning/critical: 85%/95%.
  CPU and memory warning/critical: 90%/98%. These are snapshots, not
  forecasts. Minecraft and USB controls are still simulated.
- **System → Alert sounds → Enable / test** verifies the kiosk audio
  output. New faults ring the bell without replaying on every poll.
  **Load clip** stores a local audio file (MP3/WAV/OGG, up to 1 MB and
  12 seconds) only in that browser. The bundled sound is an original
  two-strike bell; the [Cloister Bell reference](https://www.youtube.com/watch?v=JK2KGTygynU)
  is not bundled or streamed. Mute can be toggled independently.
- **Overnight screen blanking** runs from **9 PM to 8 AM Eastern** every
  day. After one minute without input, the live dashboard goes black.
  The first tap only wakes the screen. This blanks the kiosk in software;
  it does not switch off the physical backlight, suspend the Pi, stop
  transfers, or change Night Shift's server schedule.
- The standalone HTML uses demo data, not the local APIs.

### Incident playback
- **Activity → Flight Recorder** keeps the last six critical incidents in
  this browser, with up to twelve preceding polls, a fault snapshot,
  and the first few following polls while the kiosk is open. It preserves
  unavailable values as gaps and labels an unverified recovery. It does
  not collect anything when the browser is closed. Clearing browser site
  storage removes the saved incidents.
See [TARDIS migration dial setup](TARDIS-Migration-Dial.md) to temporarily show live copy and verification progress.

### Enable Overworld telemetry
The Pi reports its own metrics automatically. Once Proxmox is online, add
`AETHER_PVE_URL` (HTTPS, normally port 8006), `AETHER_PVE_NODE`, and
`AETHER_PVE_TOKEN` in the Pi checkout's existing `.env`. The token should
have read-only audit privileges (`Sys.Audit` for the monitored node,
`Datastore.Audit` for the selected storages); do not grant power or write
access. Use a hostname matching the TLS certificate and, if needed, set
`AETHER_PVE_CA` to the cluster CA PEM on the Pi. Set
`AETHER_PVE_STORAGES` to a space-separated list of storage IDs you expect
online; exclude dormant backup volumes. Restart the panel service after
editing the configuration. Without it the gauge says telemetry is missing,
not that Overworld is healthy.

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

### Night Shift tab
The tab reads the existing Pi timers; it does not create or change the
schedule. To enable its graceful early-shutdown button on a rack that
already has the Night Shift scheduler, apply
`support/install-night-early-on-tardis.py` as root on TARDIS, then run
`sudo bash support/install-night-early-on-pi.sh` from the dashboard
checkout on the Pi. Both are dry installs. The scheduled wake timer must
be armed to use the button. The manual button has no force-off path;
TARDIS retains its rsync, mount and guest checks. The UI reports control
results, not raw privileged logs.
