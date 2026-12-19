#!/usr/bin/env bash
set -euo pipefail

if [[ "${EUID}" -ne 0 ]]; then
  echo "Jalankan: sudo bash install.sh"
  exit 1
fi

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
APP_DIR="/usr/lib/domchat-lite"
DATA_DIR="/var/lib/domchat-lite"

apt-get update
apt-get install -y python3

if ! getent group domchat >/dev/null 2>&1; then
  groupadd --system domchat
fi

if ! id domchat >/dev/null 2>&1; then
  useradd --system --gid domchat --home-dir "$DATA_DIR" --no-create-home --shell /usr/sbin/nologin domchat
fi

install -d -o root -g root -m 0755 "$APP_DIR"
install -d -o domchat -g domchat -m 0750 "$DATA_DIR"
install -o root -g root -m 0644 "$SCRIPT_DIR/server.py" "$APP_DIR/server.py"
install -o root -g root -m 0644 "$SCRIPT_DIR/domchat-lite.service" /etc/systemd/system/domchat-lite.service

systemctl daemon-reload
systemctl enable --now domchat-lite.service

echo
echo "DomChat Lite server terpasang."
echo "Status: systemctl status domchat-lite"
echo "Log:    journalctl -u domchat-lite -f"
echo "Pastikan firewall LAN mengizinkan UDP 57344 dan TCP 36533."
