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

## Memory investigation

F5 reloads the page but leaves the browser process running. Compare browser,
renderer, and extension processes separately before considering a restart policy.
A small JavaScript heap does not rule out native browser memory growth.

The launcher supports optional diagnostic controls in its existing private config:

| Setting | Default | Diagnostic alternative |
| --- | --- | --- |
| `CHROMIUM_ACCESSIBILITY` | `system` | `off` disables renderer accessibility; `on` forces it |
| `CHROMIUM_EXTENSIONS` | `system` | `off` disables extensions without deleting the profile |
| `CHROMIUM_DEBUG_PORT` | `0` | `9222` enables debugging on loopback only |

`system` preserves distribution flags. The accessibility-off switch is intended
for a dedicated display investigation; restore accessibility for users who need
assistive technology. Inspect actual process flags because the distribution's
Chromium wrapper can append its own flags. Do not expose the debugging port to
the network. Debugging changes instrumentation, so use it for short heap/DOM
snapshots and disable it during comparisons against an uninstrumented baseline.

`collect-memory.py` provides bounded, read-only per-process samples from `/proc`:

```bash
python3 collect-memory.py --output /path/to/private/unique-run.jsonl \
  --label baseline --hours 24 --interval 60
```

Run as the browser user so proportional memory (PSS) is readable. Output files
are created exclusively with private permissions. The collector records memory,
swap/page-fault counters, process IDs, selected browser flags, file descriptor
counts, and extension identity/version/state at the start and end. It does not
record command lines, page URLs, page content, or extension settings. Missing
PSS means it could not be read; do not interpret it as zero. Keep artifacts outside
Git. If running under systemd, allow more than 24 hours for a 24-hour collection
(e.g. `RuntimeMaxSec=25h`) so the collector can finish and record its summary.

For a useful comparison:

1. Back up the launcher, private configuration, unit, and display schedule.
2. Record Chromium version, extension versions, process age, and existing flags.
3. Capture a baseline spanning the display's normal refresh cycle.
4. Change only one factor. Keep the profile, page, extensions, GPU flags, and
   display schedule fixed unless that factor is the subject of the test.
5. Verify the display and gateway after any controlled browser restart.
6. Compare growth after startup warmup, segmenting by browser PID. Review OOM
   events and extension updates; process replacement invalidates an uninterrupted
   growth comparison. A lower starting footprint alone does not establish a fix.
7. If an improvement persists, repeat or safely reintroduce the suspected factor
   to distinguish causation from day-to-day page variation. Avoid knowingly
   running into another household outage merely to complete a comparison.
8. Restore the previous configuration if the display regresses. Remove temporary
   debugging and unit overrides when the investigation ends.

A temporary `/run/systemd/system/dakboard-kiosk.service.d/` override can isolate
an experiment without changing the production launcher or secret-bearing config.
Such an override disappears on reboot. Document its exact filename, contents,
rollback, and collection phase; do not mistake a reboot into normal settings for
a completed treatment run. No recurring browser restart is added by these tools.

Local validation: `bash -n raspberry-pi/kiosk-display/kiosk.sh` and
`python3 -m unittest discover -s tests` from the repository root. The GitHub
Actions workflow runs these checks; it does not deploy to the display.


## Temporary memory containment

`memory-guard.py` is a condition-based containment measure, not a leak fix. Its
minute timer reads the existing privacy-filtered collector. It scopes Chromium
PIDs to `dakboard-kiosk.service`, requires two independent high-memory samples,
and applies a 30-minute restart cooldown. It triggers when the main browser PSS
reaches 300 MiB, or available RAM falls below 128 MiB while the kiosk Chromium
processes account for at least 350 MiB of PSS. Missing browser PSS does not count
as zero or trigger a restart. Unrelated memory pressure alone is insufficient.

Before queuing a restart of the kiosk service, it writes the process/memory
snapshot into `/var/lib/chap-kiosk-memory/events.jsonl`. This log rotates at
1 MiB with two backup files. The gateway unit is never restarted. The service
runs as root to read process PSS and restart the one hardcoded kiosk unit;
installed Python files must be root-owned and not writable by the browser user.
Do not grant the browser user general systemctl/sudo rights.

The guard defaults to inspection only. Without `--restart` it prints a sanitized
decision and does not modify its state or restart anything. Installation paths:

- collector and guard: `/usr/local/lib/chap-kiosk/`
- guard unit and timer: `/etc/systemd/system/`
- guard state and rotated evidence: `/var/lib/chap-kiosk-memory/` (0700)

Validate the units with `systemd-analyze verify` on the target OS, inspect one
manual dry run, then enable the timer. Inspect both the decision journal and
actual kiosk health after deployment. Record any live emergency installation,
source revision, backup, and rollback. This repository's CI validates code; it
does not automatically deploy to the Pi.

Every guard restart splits the growth comparison into separate browser-PID
segments. Count these interventions as failures of sustained stability, even
when they prevent an outage. A root-cause fix must be validated with zero guard
interventions across at least 72 hours of normal display/refresh behavior.
