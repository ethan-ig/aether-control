#!/usr/bin/env bash
# Run as root on TARDIS; pass the Pi's PUBLIC SSH key as the only argument.
set -euo pipefail
[[ $(id -u) == 0 && $# == 1 ]] || { echo "Usage as root: bash $0 'ssh-ed25519 AAAA...'" >&2; exit 1; }
read -r type key _ <<< "$1"
[[ $type == ssh-ed25519 && $key =~ ^[A-Za-z0-9+/]+=*$ ]] || { echo "Expected an Ed25519 public key" >&2; exit 1; }
ssh-keygen -l -f <(printf '%s %s\n' "$type" "$key") >&2
test -r /etc/ssh/ssh_host_ed25519_key.pub
test -x /usr/bin/sudo
test -x /usr/bin/journalctl
if getent passwd tardis-monitor >/dev/null || [[ -e /var/lib/tardis-monitor || -e /etc/sudoers.d/tardis-migration-read ]]; then
  echo "Reader already exists; not overwriting an existing account or policy." >&2
  exit 1
fi
work=$(mktemp -d)
trap 'rm -rf -- "$work"' EXIT
printf '%s\n' 'tardis-monitor ALL=(root) NOPASSWD: /usr/bin/journalctl -q -b -u tardis-recover.service -n 100 --no-pager -o json' > "$work/policy"
visudo -cf "$work/policy"
useradd --system --home-dir /var/lib/tardis-monitor --shell /bin/sh tardis-monitor
install -d -m 0755 /var/lib/tardis-monitor/.ssh
printf 'restrict,command="/usr/bin/sudo -n /usr/bin/journalctl -q -b -u tardis-recover.service -n 100 --no-pager -o json" %s %s\n' "$type" "$key" > "$work/authorized_keys"
install -o root -g root -m 0644 "$work/authorized_keys" /var/lib/tardis-monitor/.ssh/authorized_keys
install -o root -g root -m 0440 "$work/policy" /etc/sudoers.d/tardis-migration-read
runuser -u tardis-monitor -- /usr/bin/sudo -n /usr/bin/journalctl -q -b -u tardis-recover.service -n 100 --no-pager -o json >/dev/null
echo 'Reader installed. Host public key for the Pi known_hosts file:'
cat /etc/ssh/ssh_host_ed25519_key.pub
