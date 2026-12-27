#!/bin/bash
# Install an unstarted unit and a separate, read-only SSH account.
set -euo pipefail
[[ $EUID == 0 && $# == 2 ]] || { echo "Usage: $0 'ssh-ed25519 PUBLIC_KEY' PI_IPV4"; exit 1; }
public_key=$1
pi_ip=$2
here=$(cd -- "$(dirname -- "$0")" && pwd)
read -r kind key _ <<< "$public_key"
[[ $kind == ssh-ed25519 && $key =~ ^[a-zA-Z0-9+/]+=*$ ]]
/usr/bin/ssh-keygen -l -f <(printf '%s %s\n' "$kind" "$key")
/usr/bin/python3 -I -c 'from ipaddress import IPv4Address; import sys; IPv4Address(sys.argv[1])' "$pi_ip"
command -v rsync >/dev/null
command -v findmnt >/dev/null
! getent passwd tardis-sas-monitor >/dev/null
for path in /var/lib/tardis-sas-monitor /usr/local/sbin/tardis-sas-{backup.py,read-progress} /etc/systemd/system/tardis-sas-backup.service; do
  [[ ! -e $path && ! -L $path ]] || { echo "Already installed or unexpected path: $path"; exit 1; }
done
install -o root -g root -m 0755 "$here/tardis-sas-backup.py" "$here/tardis-sas-read-progress" /usr/local/sbin/
install -o root -g root -m 0644 "$here/tardis-sas-backup.service" /etc/systemd/system/
useradd --system --home-dir /var/lib/tardis-sas-monitor --shell /bin/sh tardis-sas-monitor
install -d -o root -g root -m 0755 /var/lib/tardis-sas-monitor/.ssh
(
  umask 022
  set -o noclobber
  printf 'restrict,from="%s",command="/usr/local/sbin/tardis-sas-read-progress" %s %s\n' "$pi_ip" "$kind" "$key" \
    > /var/lib/tardis-sas-monitor/.ssh/authorized_keys
)
systemctl daemon-reload
echo 'Installed only. No copy started and no schedule or disks changed.'
