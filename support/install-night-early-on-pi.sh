#!/bin/bash
set -euo pipefail
cd -- "$(dirname -- "$0")"
[[ $(hostname -s) == controller && $(id -u) == 0 ]] || { echo 'Run with sudo on controller'; exit 1; }
test -x /usr/local/sbin/tardis-night-pi
test -s /etc/tardis-night/config.json
user=${SUDO_USER:-controller}
[[ $user =~ ^[a-z_][a-z0-9_-]*$ && $user != root ]] || { echo 'Run with sudo as the dashboard user'; exit 1; }
policy=$(mktemp)
trap 'rm -f -- "$policy"' EXIT
printf '%s ALL=(root) NOPASSWD: /usr/bin/systemctl --no-block start tardis-night-early.service\n' "$user" > "$policy"
visudo -cf "$policy"
install -m 0755 tardis-night-early /usr/local/sbin/tardis-night-early
install -m 0644 tardis-night-early.service /etc/systemd/system/tardis-night-early.service
install -m 0440 "$policy" /etc/sudoers.d/tardis-night-early
systemctl daemon-reload
echo 'Early shutdown bridge installed. No power action taken.'
