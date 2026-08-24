#!/bin/zsh
set -euo pipefail

PROFILE_PATTERN=".dakboard-chrome-profile"

echo "Stopping DAKboard Chrome kiosk profile..."

if pgrep -f "$PROFILE_PATTERN" >/dev/null 2>&1; then
  pkill -f "$PROFILE_PATTERN"
  echo "Stopped."
else
  echo "No DAKboard Chrome kiosk process found."
fi
