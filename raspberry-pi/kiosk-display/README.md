# Raspberry Pi DAKboard Kiosk

This directory contains a reusable Raspberry Pi DAKboard kiosk configuration.
It is intended for a dedicated display node running Chromium in kiosk mode.

## Runtime

- Host: `raspberrypi-kiosk.local` or your own SSH host alias
- User: `pi`
- Service: `dakboard-kiosk.service`
- Script: `/home/pi/kiosk.sh`
- Private config: `/etc/default/dakboard-kiosk`
- Browser: Chromium kiosk mode
- Display schedule: `pi` user crontab
- Log: `/home/pi/kiosk.log`

## Managed Files

```text
kiosk.sh                  -> /home/pi/kiosk.sh
dakboard-kiosk.service    -> /etc/systemd/system/dakboard-kiosk.service
pi.crontab                -> pi user's crontab
```

The private DAKboard URL is intentionally not stored in Git. It belongs in:

```text
/etc/default/dakboard-kiosk
```

The file is loaded by systemd before the service runs as `pi`, so it can remain
owned by `root:root` with `0600` permissions.

## Operational Behavior

The kiosk script:

- waits for X display readiness
- waits for the DAKboard URL to respond before launching Chromium
- disables screen blanking and DPMS
- starts `unclutter` once to hide the mouse cursor
- normalizes Chromium crash-restore state
- launches Chromium in kiosk mode
- sends one recovery reload if Chromium starts with a blank/untitled page

Cron turns HDMI off at 23:00 and on at 06:00, then reloads Chromium at 06:01.

## Install

From a management machine with SSH access:

```bash
PI_HOST=raspberrypi-kiosk.local

scp raspberry-pi/kiosk-display/kiosk.sh "$PI_HOST:/tmp/kiosk.sh"
scp raspberry-pi/kiosk-display/dakboard-kiosk.service "$PI_HOST:/tmp/dakboard-kiosk.service"
scp raspberry-pi/kiosk-display/pi.crontab "$PI_HOST:/tmp/pi.crontab"
scp raspberry-pi/kiosk-display/dakboard-kiosk.env.example "$PI_HOST:/tmp/dakboard-kiosk.env.example"

ssh "$PI_HOST" '
  install -m 0755 /tmp/kiosk.sh /home/pi/kiosk.sh
  sudo install -m 0644 /tmp/dakboard-kiosk.service /etc/systemd/system/dakboard-kiosk.service
  if [ ! -f /etc/default/dakboard-kiosk ]; then
    sudo install -m 0600 /tmp/dakboard-kiosk.env.example /etc/default/dakboard-kiosk
    echo "Edit /etc/default/dakboard-kiosk before starting the service."
  fi
  crontab /tmp/pi.crontab
  sudo systemctl daemon-reload
  sudo systemctl enable dakboard-kiosk.service
  sudo systemctl restart dakboard-kiosk.service
'
```

## Validate

```bash
PI_HOST=raspberrypi-kiosk.local

ssh "$PI_HOST" 'systemctl status dakboard-kiosk.service --no-pager -l'
ssh "$PI_HOST" 'DISPLAY=:0 XAUTHORITY=/home/pi/.Xauthority xdotool getactivewindow getwindowname'
ssh "$PI_HOST" 'tail -80 /home/pi/kiosk.log'
```

For visual validation:

```bash
PI_HOST=raspberrypi-kiosk.local

ssh "$PI_HOST" 'DISPLAY=:0 XAUTHORITY=/home/pi/.Xauthority scrot /tmp/raspberrypi-kiosk-screen.png'
scp "$PI_HOST:/tmp/raspberrypi-kiosk-screen.png" /tmp/raspberrypi-kiosk-screen.png
```
