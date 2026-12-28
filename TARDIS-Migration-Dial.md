# Temporary TARDIS migration dial

The backend is off by default. Existing rack health, Flight Recorder, and
alerts still run, including while the overnight kiosk screen is blank.

If root SSH from the Pi to Proxmox already works and the host key is verified, run
`bash scripts/connect-tardis-migration.sh PROXMOX_HOST TOTAL_BYTES RESUME_BYTES INVOCATION_ID`.
Otherwise use the manual setup below.

1. On the Pi, as the account running Aether Control (not root), create a
   dedicated key. Do not overwrite an existing key.

   ```sh
   mkdir -p ~/.ssh
   chmod 700 ~/.ssh
   ssh-keygen -t ed25519 -f ~/.ssh/tardis-migration -N '' -C tardis-migration
   cat ~/.ssh/tardis-migration.pub
   ```

2. Copy `scripts/install-tardis-migration-reader.sh` to the Proxmox host
   over your normal admin connection and run it as root with the Pi's
   **public** key as one quoted argument. It creates a restricted account
   and prints the Proxmox host's **public** key. The SSH key can only read
   the last 100 entries from the current boot of `tardis-recover.service`.
   It cannot open a shell, allocate a terminal, or forward ports. Nothing
   stops, restarts, reads disks, or changes the migration job.

3. On the Pi, make `~/.ssh/tardis-migration-known_hosts` with one line:
   the Proxmox address, a space, then the host public key printed in step
   2 (including its `ssh-ed25519` prefix). Do not use a raw keyscan as
   verification. Test from the Pi before enabling:
   
   ```sh
   ssh -F /dev/null -T -i ~/.ssh/tardis-migration \
     -o IdentitiesOnly=yes -o BatchMode=yes -o StrictHostKeyChecking=yes \
     -o UserKnownHostsFile="$HOME/.ssh/tardis-migration-known_hosts" \
     -o GlobalKnownHostsFile=/dev/null -o HostKeyAlgorithms=ssh-ed25519 \
     tardis-monitor@YOUR_PROXMOX_ADDRESS progress | wc -l
   ```

4. Create `~/.config/aether-control/migration.json` on the Pi. Example values
   below are placeholders. Use the systemd invocation ID printed by
   `systemd-run` for this run and the correct total and resume-offset bytes.

   ```json
   {"host":"tardis.example","total_bytes":1000000,"resume_bytes":200000,"invocation":"00000000000000000000000000000000"}
   ```

   The dial automatically follows the newest activation in the current
   boot's journal. No Proxmox restart, SSH change, or daily reconfiguration
   is needed. The estimated resume offset only applies to the configured
   activation. After another resume, the dial shows bytes copied this run
   and live speed, but no overall copy percentage or ETA: adding rsync
   counters across interrupted runs can count work twice.
   Speed uses up to five minutes of journal samples from a single run
   (with a warm-up); full verification uses its own percentage. Success requires
   the explicit verification message, not merely rsync reaching 100%.
   Rack health returns to the large dial immediately after a transfer stops.
   A smaller line confirms verification for 45 seconds.

**Disable:** System → Transfer dial off restores the health dial
immediately. To stop journal polling altogether, rename or remove
`~/.config/aether-control/migration.json` on the Pi. To retire SSH access,
remove `/etc/sudoers.d/tardis-migration-read` on Proxmox and remove the
dedicated account using `userdel tardis-monitor` (without `-r`)
then remove its dedicated authorized-keys file.
