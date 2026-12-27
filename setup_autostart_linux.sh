#!/usr/bin/env bash
set -euo pipefail

APP_DIR="$(cd "$(dirname "$0")" && pwd)"
RUN_USER="${SUDO_USER:-$USER}"
DISPLAY_VAL="${DISPLAY:-:10}"
SERVICE_NAME="prophunter"
SERVICE_FILE="/etc/systemd/system/${SERVICE_NAME}.service"

if ! command -v python3 >/dev/null 2>&1; then
  echo "[LOI] Chua cai python3. Chay: sudo apt update && sudo apt install -y python3 python3-pip"
  exit 1
fi

if ! python3 -c "import flask, waitress" >/dev/null 2>&1; then
  echo "Dang cai Flask va Waitress..."
  python3 -m pip install --user flask waitress
fi

PY_BIN="$(command -v python3)"
XAUTH_FILE="/home/${RUN_USER}/.Xauthority"
if [ "$RUN_USER" = "root" ]; then
  XAUTH_FILE="/root/.Xauthority"
fi

echo "Dang tao systemd service ${SERVICE_FILE} (User=${RUN_USER}, DISPLAY=${DISPLAY_VAL})..."

UNIT_CONTENT="[Unit]
Description=PropHunter v1.01 Bridge Server (Thorium Cloud)
After=network-online.target xrdp.service
Wants=network-online.target

[Service]
Type=simple
User=${RUN_USER}
WorkingDirectory=${APP_DIR}
Environment=PYTHONUNBUFFERED=1
Environment=DISPLAY=${DISPLAY_VAL}
Environment=XAUTHORITY=${XAUTH_FILE}
ExecStart=${PY_BIN} ${APP_DIR}/bridge_server.py
Restart=always
RestartSec=5

[Install]
WantedBy=multi-user.target
"

if [ "$(id -u)" -eq 0 ]; then
  printf "%s" "$UNIT_CONTENT" > "$SERVICE_FILE"
  systemctl daemon-reload
  systemctl enable "$SERVICE_NAME"
  systemctl restart "$SERVICE_NAME"
else
  printf "%s" "$UNIT_CONTENT" | sudo tee "$SERVICE_FILE" >/dev/null
  sudo systemctl daemon-reload
  sudo systemctl enable "$SERVICE_NAME"
  sudo systemctl restart "$SERVICE_NAME"
fi

echo "[XONG] Da cai dat va khoi chay ${SERVICE_NAME}.service!"
echo "Xem log: sudo journalctl -u ${SERVICE_NAME} -f"
