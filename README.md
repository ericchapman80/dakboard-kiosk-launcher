# DAKboard Kiosk Launcher

Kiosk launchers and runtime configuration for DAKboard displays.

This repository contains two platform targets:

```text
macos/
  Start-DAKboard.command
  Stop-DAKboard.command
  dakboard.env.example

raspberry-pi/
  kiosk-display/
    kiosk.sh
    dakboard-kiosk.service
    dakboard-kiosk.env.example
    pi.crontab
```

## macOS

Use the macOS launcher when a Mac is driving DAKboard on an extended display.

See [macos/README.md](macos/README.md).

## Raspberry Pi

Use the Raspberry Pi configuration for a dedicated Chromium kiosk display node.

See [raspberry-pi/kiosk-display/README.md](raspberry-pi/kiosk-display/README.md).

## Secrets

Do not commit private DAKboard screen URLs.

- macOS local config: `macos/dakboard.env`
- Raspberry Pi local config: `/etc/default/dakboard-kiosk`

Only example placeholder URLs are stored in Git.

## License

MIT
