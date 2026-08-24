#!/bin/zsh
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"

CONFIG_FILE="$SCRIPT_DIR/dakboard.env"
if [[ ! -f "$CONFIG_FILE" ]]; then
  CONFIG_FILE="$HOME/.dakboard-kiosk.env"
fi

if [[ ! -f "$CONFIG_FILE" ]]; then
  echo "Missing config file."
  echo
  echo "Create one of these:"
  echo "  $SCRIPT_DIR/dakboard.env"
  echo "  $HOME/.dakboard-kiosk.env"
  echo
  echo "You can copy dakboard.env.example to dakboard.env and edit it."
  exit 1
fi

source "$CONFIG_FILE"

if [[ -z "${DAKBOARD_URL:-}" ]]; then
  echo "DAKBOARD_URL is not set in $CONFIG_FILE"
  exit 1
fi

WINDOW_X="${WINDOW_X:-1440}"
WINDOW_Y="${WINDOW_Y:-0}"
WINDOW_WIDTH="${WINDOW_WIDTH:-1440}"
WINDOW_HEIGHT="${WINDOW_HEIGHT:-900}"
CHROME_PROFILE="${CHROME_PROFILE:-$HOME/.dakboard-chrome-profile}"

open -na "Google Chrome" --args \
  --user-data-dir="$CHROME_PROFILE" \
  --new-window \
  --kiosk "$DAKBOARD_URL" \
  --window-position="$WINDOW_X,$WINDOW_Y" \
  --window-size="$WINDOW_WIDTH,$WINDOW_HEIGHT" \
  --no-first-run \
  --disable-session-crashed-bubble
