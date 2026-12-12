#!/usr/bin/env bash
# Run once as root on an Ubuntu 24.04 EC2 instance: ./ec2-bootstrap.sh <repo-url> [branch]
set -euo pipefail

repo_url=${1:?Usage: ec2-bootstrap.sh <repo-url> [branch]}
branch=${2:-main}
app_dir=/opt/startup-os
service_user=startup-os

if [ "$(id -u)" -ne 0 ]; then
  echo "Run this script as root." >&2
  exit 1
fi

apt-get update
apt-get install --yes git python3 python3-venv ca-certificates

id -u "$service_user" >/dev/null 2>&1 || useradd --system --create-home --home-dir "$app_dir" --shell /usr/sbin/nologin "$service_user"
install --directory --owner="$service_user" --group="$service_user" /var/lib/startup-os
install --directory --owner=root --group="$service_user" --mode=750 /etc/startup-os

if [ ! -d "$app_dir/.git" ]; then
  runuser --user="$service_user" -- git clone --branch "$branch" --single-branch "$repo_url" "$app_dir"
fi

runuser --user="$service_user" -- python3 -m venv "$app_dir/.venv"
runuser --user="$service_user" -- "$app_dir/.venv/bin/pip" install --quiet --requirement "$app_dir/requirements.txt"
if [ ! -e /etc/startup-os/bot.env ]; then
  install --mode=600 --owner=root --group="$service_user" /dev/null /etc/startup-os/bot.env
fi
install --mode=644 "$app_dir/deploy/startup-os.service" /etc/systemd/system/startup-os.service
systemctl daemon-reload
systemctl enable startup-os

echo "Bootstrap complete. Add /etc/startup-os/bot.env and the Google OAuth files, then run: systemctl start startup-os"
