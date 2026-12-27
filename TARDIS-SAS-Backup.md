# SAS backup dial on Aether Control

This is separate from the temporary recovery migration. Set it up only
after recovery is verified and the SAS destination has been built and tested.
Nothing in this update creates a pool, formats media, removes source files,
starts a copy automatically, or changes Night Shift.

## Prepare the dedicated copy

1. On the Pi, create a new dedicated Ed25519 key (do not overwrite keys):
   `ssh-keygen -t ed25519 -f ~/.ssh/tardis-sas-monitor -N ''`.
   Print only the public key with `cat ~/.ssh/tardis-sas-monitor.pub`.
2. On TARDIS, run the release's
   `bash support/install-sas-backup-on-tardis.sh 'SSH_PUBLIC_KEY' PI_IPV4`
   as root. This installs an **unstarted** service and a separate Pi-IP-only
   forced SSH command. That command can read only the backup summary and the
   service state, with no sudo or access to filenames or logs.
3. Under the Pi dashboard account, create
   `~/.config/aether-control/sas-backup.json` with
   `{"host":"tardis.example"}`; use the same host as the migration reader.
   It uses the **existing pinned** host key from
   `~/.ssh/tardis-migration-known_hosts`, not a new unverified key.
4. On TARDIS, verify the three independent mounted filesystems with
   `findmnt -o TARGET,SOURCE,UUID`. Within the **already mounted, intended**
   SAS destination, reserve two **new, empty** directories named `hdd-1`
   and `hdd-2`. Do not repurpose recovery directories. Create
   `/etc/tardis-sas-backup.json` as root, mode 0600, with the actual mount
   points and filesystem UUIDs (or exact ZFS dataset name as shown in SOURCE).
   These placeholders are intentionally not a runnable configuration:

   ```json
   {
     "sources": [
       {"path": "/mnt/media1", "id": "FILESYSTEM-UUID-ONE"},
       {"path": "/mnt/media2", "id": "FILESYSTEM-UUID-TWO"}
     ],
     "destination": {"path": "/mnt/sas-backup", "id": "pool/backup"}
   }
   ```

   The service checks all mount identities, refuses nested mounts and a shared
   filesystem, and copies each source to its own directory. It copies regular
   files/directories only, never traverses other mounted filesystems, and uses
   no delete option. It does update existing files inside those dedicated
   backup directories. It is not a general-purpose ACL, symlink, VM, or system
   backup. Keep source media unchanged while it runs.

## Start, pause, resume

On TARDIS: `systemctl start tardis-sas-backup.service`.
Pause gracefully with `systemctl stop tardis-sas-backup.service`; wait for
it to stop before powering down. Start the same unit to resume. No enable at
boot and no automatic change to Night Shift. Check the server log with
`journalctl -u tardis-sas-backup.service -n 30 --no-pager`. Pausing or starting
the separate recovery job is not part of these commands.

The big dial shows rack health by default. While a transfer is copying or
verifying, the big dial shows its progress and a smaller line shows rack
health. During a pause or loss of contact, the last saved percentage moves
to the small line, including after restarting the Pi. On resume the copy inventories
which files rsync would skip by size and modification time, then counts the
new bytes against both source trees. The saved percentage may move down a little
if an interrupted file needs recopying. The number is progress toward having
both libraries on SAS, not the percentage of data added in today's session.
Only a successful final checksum dry run yields 100%; no automatic source
deletion or conversion follows. Untracked `cp` jobs or manually launched
rsync commands do not report to the dial.

**Night Shift:** it was configured for the recovery job, not this new backup.
Pause the SAS job yourself before the scheduled shutdown window, or leave
automatic shutdown off while testing this job. The dial does not change power
or restart a stopped copy.
