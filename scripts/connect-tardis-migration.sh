#!/usr/bin/env bash
# Run on the Pi as the user running Aether Control. Uses existing root SSH
# solely to install the constrained journal reader, not to poll progress.
set -euo pipefail
[[ $# == 4 && $1 =~ ^[a-zA-Z0-9][a-zA-Z0-9.-]*$ && $2 =~ ^[1-9][0-9]*$ && $3 =~ ^[0-9]+$ && $4 =~ ^[a-f0-9]{32}$ ]] ||
  { echo "Usage: bash $0 PROXMOX_HOST TOTAL_BYTES RESUME_BYTES INVOCATION_ID" >&2; exit 1; }
host=$1
dir=$(cd -- "$(dirname -- "$0")" && pwd)
umask 077
mkdir -p "$HOME/.ssh" "$HOME/.config/aether-control"
key="$HOME/.ssh/tardis-migration"
known="$HOME/.ssh/tardis-migration-known_hosts"
[[ -f $key ]] || ssh-keygen -q -t ed25519 -f "$key" -N '' -C tardis-migration
tmp=$(mktemp -d)
trap 'rm -rf -- "$tmp"' EXIT
public=$(ssh-keygen -y -P '' -f "$key")
read -r type blob _ <<< "$public"
[[ $type == ssh-ed25519 && $blob =~ ^[A-Za-z0-9+/]+=*$ ]] || { echo 'Invalid Pi key' >&2; exit 1; }
# No untrusted input is interpolated into the remote command.
setup="bash -s -- '$type $blob'"
if [[ ! -f $known ]]; then
  out=$(ssh -T -o StrictHostKeyChecking=yes "root@$host" "$setup" < "$dir/install-tardis-migration-reader.sh")
  host_pub=$(printf '%s\n' "$out" | awk '$1=="ssh-ed25519" {print $1, $2}')
  [[ $host_pub =~ ^ssh-ed25519\ [A-Za-z0-9+/]+=*$ ]] || { echo 'Missing TARDIS host key' >&2; exit 1; }
  printf '%s %s\n' "$host" "$host_pub" > "$tmp/known_hosts"
  install -m 0600 "$tmp/known_hosts" "$known"
fi
if ! ssh -F /dev/null -T -i "$key" -o IdentitiesOnly=yes -o BatchMode=yes \
  -o StrictHostKeyChecking=yes -o "UserKnownHostsFile=$known" -o GlobalKnownHostsFile=/dev/null \
  -o HostKeyAlgorithms=ssh-ed25519 -o ConnectTimeout=5 "tardis-monitor@$host" progress > "$tmp/journal"; then
  echo 'The restricted journal connection failed; the dial configuration was not changed.' >&2
  exit 1
fi
python3 - "$tmp/journal" "$tmp/config" "$@" <<'PY'
import json, sys
journal, cfg, host, total, offset, invocation = sys.argv[1:]
total, offset = int(total), int(offset)
if not 0 <= offset < total:
    sys.exit("Resume offset must be between zero and the total.")
with open(journal, encoding="utf-8") as handle:
    if not any((row.get("_SYSTEMD_INVOCATION_ID") or row.get("INVOCATION_ID")) == invocation
               for row in map(json.loads, handle)):
        sys.exit("The requested migration invocation was not found in the last 100 journal entries.")
with open(cfg, "w", encoding="utf-8") as handle:
    json.dump(dict(host=host, total_bytes=total, resume_bytes=offset, invocation=invocation), handle)
PY
install -m 0600 "$tmp/config" "$HOME/.config/aether-control/migration.json"
echo 'Migration dial enabled. Open the Rack page on the Pi.'
