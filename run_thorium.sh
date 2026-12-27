#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"

if ! command -v python3 >/dev/null 2>&1; then
  echo "Chua cai python3. Cai dat: sudo apt update && sudo apt install -y python3 python3-pip"
  exit 1
fi

if ! python3 -c "import flask, waitress" >/dev/null 2>&1; then
  echo "Dang cai Flask va Waitress..."
  python3 -m pip install --user flask waitress
fi

THORIUM_BIN="${THORIUM_PATH:-}"
if [ -z "$THORIUM_BIN" ]; then
  if command -v thorium-browser >/dev/null 2>&1; then
    THORIUM_BIN="thorium-browser"
  elif command -v thorium >/dev/null 2>&1; then
    THORIUM_BIN="thorium"
  else
    echo "Khong tim thay Thorium. Hay cai Thorium (.deb) hoac dat bien THORIUM_PATH."
    exit 1
  fi
fi

# Chay Bridge server (neu muon truy cap tu ben ngoai VM, dat PROPHUNTER_HOST=0.0.0.0 va PROPHUNTER_ALLOWED_HOSTS=<IP_VM>:5050)
nohup python3 bridge_server.py > bridge.log 2>&1 &
sleep 3

PORT="${PROPHUNTER_PORT:-5050}"
COMMON_FLAGS=(
  --disable-background-timer-throttling
  --disable-backgrounding-occluded-windows
  --disable-renderer-backgrounding
  --no-first-run
  --no-default-browser-check
)
if [ "$(id -u)" -eq 0 ]; then
  COMMON_FLAGS+=(--no-sandbox)
fi

URLS1=("http://127.0.0.1:${PORT}")
if [ -f "links_may1.txt" ]; then
  while IFS= read -r line || [ -n "$line" ]; do
    line="${line//$'\r'/}"
    [ -n "$line" ] && URLS1+=("$line")
  done < "links_may1.txt"
fi

"$THORIUM_BIN" "--user-data-dir=$(pwd)/thorium_profile_may1" "${COMMON_FLAGS[@]}" "${URLS1[@]}" >/dev/null 2>&1 &

URLS2=()
if [ -f "links_may1_edge2.txt" ]; then
  while IFS= read -r line || [ -n "$line" ]; do
    line="${line//$'\r'/}"
    [ -n "$line" ] && URLS2+=("$line")
  done < "links_may1_edge2.txt"
fi

if [ "${#URLS2[@]}" -gt 0 ]; then
  sleep 2
  "$THORIUM_BIN" "--user-data-dir=$(pwd)/thorium_profile_may1_edge2" "${COMMON_FLAGS[@]}" "${URLS2[@]}" >/dev/null 2>&1 &
fi

echo "PropHunter v1.01 (Thorium) da khoi chay tai http://127.0.0.1:${PORT}"
