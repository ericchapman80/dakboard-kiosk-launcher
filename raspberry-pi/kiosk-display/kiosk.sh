#!/bin/bash
set -uo pipefail

export DISPLAY="${DISPLAY:-:0}"
export XAUTHORITY="${XAUTHORITY:-/home/pi/.Xauthority}"

DAKBOARD_ENV="${DAKBOARD_ENV:-/etc/default/dakboard-kiosk}"
if [ -r "$DAKBOARD_ENV" ]; then
  # shellcheck disable=SC1090
  source "$DAKBOARD_ENV"
fi

DAKBOARD_URL="${DAKBOARD_URL:-}"
LOG_FILE="${LOG_FILE:-/home/pi/kiosk.log}"
CHROMIUM_BIN="${CHROMIUM_BIN:-/usr/bin/chromium-browser}"
STARTUP_DELAY_SECONDS="${STARTUP_DELAY_SECONDS:-10}"
READY_RETRIES="${READY_RETRIES:-30}"
READY_SLEEP_SECONDS="${READY_SLEEP_SECONDS:-2}"
UNTITLED_RELOAD_SECONDS="${UNTITLED_RELOAD_SECONDS:-30}"
CHROMIUM_ACCESSIBILITY="${CHROMIUM_ACCESSIBILITY:-system}"
CHROMIUM_EXTENSIONS="${CHROMIUM_EXTENSIONS:-system}"
CHROMIUM_DEBUG_PORT="${CHROMIUM_DEBUG_PORT:-0}"
CHROMIUM_ARGS=(--noerrdialogs --disable-infobars --disable-gpu)

configure_browser() {
  case "$CHROMIUM_ACCESSIBILITY" in
    system) ;;
    off) CHROMIUM_ARGS+=(--disable-renderer-accessibility) ;;
    on) CHROMIUM_ARGS+=(--force-renderer-accessibility) ;;
    *) log "Invalid CHROMIUM_ACCESSIBILITY; use system, off, or on"; return 64 ;;
  esac
  case "$CHROMIUM_EXTENSIONS" in
    system) ;;
    off) CHROMIUM_ARGS+=(--disable-extensions) ;;
    *) log "Invalid CHROMIUM_EXTENSIONS; use system or off"; return 64 ;;
  esac
  case "$CHROMIUM_DEBUG_PORT" in
    0) ;;
    9222)
      CHROMIUM_ARGS+=(--remote-debugging-address=127.0.0.1 --remote-debugging-port=9222)
      ;;
    *) log "Invalid CHROMIUM_DEBUG_PORT; use 0 or 9222"; return 64 ;;
  esac
}

log() {
  printf '%s %s\n' "$(date '+%Y-%m-%d %H:%M:%S')" "$*" | tee -a "$LOG_FILE"
}

wait_for_x() {
  local attempt=1
  while [ "$attempt" -le "$READY_RETRIES" ]; do
    if xset q >/dev/null 2>&1; then
      return 0
    fi
    log "Waiting for X display ${DISPLAY} (${attempt}/${READY_RETRIES})"
    sleep "$READY_SLEEP_SECONDS"
    attempt=$((attempt + 1))
  done
  log "X display ${DISPLAY} was not ready; continuing anyway"
  return 0
}

wait_for_dakboard() {
  local attempt=1
  while [ "$attempt" -le "$READY_RETRIES" ]; do
    if curl -fsSIL --max-time 10 "$DAKBOARD_URL" >/dev/null 2>&1; then
      return 0
    fi
    log "Waiting for DAKboard URL (${attempt}/${READY_RETRIES})"
    sleep "$READY_SLEEP_SECONDS"
    attempt=$((attempt + 1))
  done
  log "DAKboard URL did not validate before launch; launching Chromium anyway"
  return 0
}

fix_chromium_profile_state() {
  local prefs="/home/pi/.config/chromium/Default/Preferences"
  if [ -f "$prefs" ]; then
    sed -i 's/"exited_cleanly":false/"exited_cleanly":true/g' "$prefs"
    sed -i 's/"exit_type":"Crashed"/"exit_type":"Normal"/g' "$prefs"
  fi
}

start_helpers() {
  xset s noblank || true
  xset s off || true
  xset -dpms || true
  pgrep -x unclutter >/dev/null 2>&1 || unclutter -idle 0.5 -root &
}

reload_if_blank() {
  sleep "$UNTITLED_RELOAD_SECONDS"
  local title
  title="$(xdotool getactivewindow getwindowname 2>/dev/null || true)"
  case "$title" in
    ""|"Untitled - Chromium"|"New Tab - Chromium")
      log "Chromium title is '${title:-empty}'; sending one recovery reload"
      xdotool key F5 || true
      ;;
    *)
      log "Chromium title after startup: $title"
      ;;
  esac
}

main() {
  log "Starting DAKboard kiosk"
  if [ -z "$DAKBOARD_URL" ]; then
    log "DAKBOARD_URL is not set. Configure it in $DAKBOARD_ENV."
    exit 1
  fi
  configure_browser || return $?

  sleep "$STARTUP_DELAY_SECONDS"
  wait_for_x
  wait_for_dakboard
  start_helpers
  fix_chromium_profile_state

  "$CHROMIUM_BIN" \
    "${CHROMIUM_ARGS[@]}" \
    --kiosk "$DAKBOARD_URL" &

  local chromium_pid=$!
  reload_if_blank &
  wait "$chromium_pid"
}

main "$@"
