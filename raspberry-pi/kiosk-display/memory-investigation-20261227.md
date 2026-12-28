# Chromium memory investigation — 2026-12-27

## Evidence

The original 24-hour run showed approximately 257 MiB of main-browser PSS growth.
The accessibility-off run completed Dec 5–6 with 1,340 samples, the same main
browser PID throughout, unchanged extension metadata, and no OOM during collection.
Its main-browser PSS rose from 92.6 to 357.7 MiB (+265.2 MiB); the fitted slope
after the first 30 minutes was 9.72 MiB/hour. Gateway PSS changed by about 1.6 MiB.
These runs do not support forced accessibility as the sole explanation. Short CDP
snapshots showed approximately 3 MiB DAKboard JS heap and 8 MiB extension JS heap;
these snapshots alone cannot exclude every JavaScript/page-related retention path.

On Dec 27 the clock was reported frozen around 20:00 EST. SSH stalled before the
server banner, while ICMP remained responsive. At 21:49:52 EST the kernel recorded
a global OOM killing Chromium's main process (PID 26008, anonymous RSS 490012 KiB).
The kiosk supervisor restarted at 21:50:01. Host uptime remained 24 days; the Pi
had not rebooted. The gateway had zero restarts since its Dec 3 deployment.
Load averages immediately after recovery were 17.08 / 37.12 / 41.25. No matching
storage/undervoltage error appeared in the filtered incident interval; this does
not certify SD-card health. Current throttle flags were zero.

## Incident containment and next experiment

This is an explicitly authorized incident-recovery change on a systemd host not
managed by Argo. It is not an automatic CI deployment. Source is tracked in
`fix/kiosk-memory-containment` and draft PR #1. Main remains unchanged pending
review. The experiment and guard must be reviewed after the comparison.

A 24-hour extensions-off, accessibility-off collection began Dec 27 at 21:57:54
EST and is expected to finish Dec 28 around 21:58 EST. Main browser PID at start:
2922. GPU mode, page, user profile, scheduled F5, and display schedule are retained.
Remote debugging is disabled. Extension profile data was not removed.

The installed experiment launcher is derived from the previously measured
accessibility-off launcher by adding only `--disable-extensions`. The original
`/home/pi/kiosk.sh` and private configuration were not changed. A persistent
`85-extension-memory-trial.conf` drop-in points to the root-owned generated
launcher under `/usr/local/lib/chap-kiosk/`. The earlier `/run` trial override was
removed after backing it up. This trial therefore survives reboot; its transient
collector does not. Treat any reboot or browser PID change as a new segment.

A root-owned systemd guard checks memory each minute, uses two independent samples
and a cooldown, and captures evidence before queuing a kiosk-only restart. Guard
interventions are containment events, not successful stability results. They must
be accounted for when analyzing growth and count against the 72-hour acceptance
criterion. No gateway, networking, or authentication settings were changed.

An installation umask initially left the new code directory inaccessible to the
browser user, causing four launcher retries before the collection began. Its
mode was corrected to 0755 and the trial started successfully. Do not count those
startup retries as memory-guard interventions. Always explicitly validate directory
traversal permissions for the service user when installing with a private umask.

## Runtime inventory and rollback

- Guard source: `memory-guard.py` and `collect-memory.py` under
  `/usr/local/lib/chap-kiosk/`; root-owned files, directory mode 0755.
- Experiment launcher: `/usr/local/lib/chap-kiosk/extensions-off.sh`;
  SHA256 `dcdbe028dbf9de7ba540803e7a6d16dbfe62e2ea6190e6c281fe8798d1b56d23`.
- Guard service/timer: `chap-kiosk-memory-guard.service` / `.timer`.
- Guard state/evidence: `/var/lib/chap-kiosk-memory/` (root-only, rotated event log).
- Collection: `/home/pi/backups/kiosk-extensions-off-20261227-215651/`.
- Root-only backup and rollback: `/var/backups/chap-kiosk-memory-20261227-215651/`.
- Backup archive SHA256:
  `ec875b70a8d259947911ea4efc82df6d06dffdc3234fe83ae9b2023333d75a99`.
- A protected off-device copy was hash-verified in the operator's CHAP backups.

Rollback command on the Pi:

```bash
sudo /bin/bash /var/backups/chap-kiosk-memory-20261227-215651/rollback.sh
```

It disables the guard timer, stops this collector, removes the new unit/drop-in
files, restores the previous runtime override, and restarts the kiosk. Inactive
installed code and evidence remain for inspection. The root-only rollback script
must not be moved into a directory writable by the browser user and executed as
root. Do not publish configuration archives, screenshots, or raw logs.

## Validation and next decision

Twelve local tests pass and the GitHub Actions validation run passed. Target
`systemd-analyze verify` passed. The guard identified the kiosk cgroup, completed
its first checks successfully, and queued no restart. Actual browser flags showed
accessibility and extensions disabled, GPU mode retained, and debugging off.
The initial screenshot showed the current clock, calendar, and weather. Initial
memory samples showed the same browser PID and zero additional OOM kills.

At the next review, check collector completion, extension versions, PID segments,
post-warmup main-browser PSS/private dirty growth, kernel OOMs, and guard events.
If growth persists without extensions, proceed to bounded native-allocation
profiling. If growth improves, isolate extensions individually before attributing
the cause. Chromium remains version 126 on Raspbian 11; a supported OS/browser
migration with rollback and native serial validation is a separate maintenance
work item. This incident does not establish that the leak is fixed.
