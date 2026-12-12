#!/usr/bin/env bash
# Called by AWS Systems Manager after a GitHub Actions deployment.
set -euo pipefail

app_dir=/opt/startup-os
service_user=startup-os

if [ "$(id -u)" -ne 0 ]; then
  echo "Run this script as root." >&2
  exit 1
fi

runuser --user="$service_user" -- git -C "$app_dir" pull --ff-only origin main
runuser --user="$service_user" -- "$app_dir/.venv/bin/pip" install --quiet --requirement "$app_dir/requirements.txt"
install --mode=644 "$app_dir/deploy/startup-os.service" /etc/systemd/system/startup-os.service
systemctl daemon-reload
systemctl restart startup-os
systemctl --no-pager --full status startup-os
