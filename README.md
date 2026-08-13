# DAKboard Kiosk Launcher for macOS

A small macOS launcher for opening a DAKboard URL in Google Chrome kiosk mode on an extended display.

This is useful when a MacBook is used for normal work on its built-in screen while an external monitor shows DAKboard.

## What This Does

- Opens DAKboard in a dedicated Chrome profile
- Uses Chrome kiosk mode
- Targets an external 1440x900 display
- Keeps the normal Chrome profile separate
- Includes a stop script for getting out of kiosk mode

## Requirements

- macOS
- Google Chrome installed
- An external display connected in extended display mode
- A DAKboard private screen URL

## Display Setup

On the MacBook:

1. Open **System Settings**
2. Go to **Displays**
3. Make sure the external monitor is set as an **extended display**, not mirrored
4. Arrange the external monitor to the right or left of the MacBook display

The default script assumes the external monitor is to the **right** of the MacBook display.

## Quick Start

Clone this repository:

```bash
git clone https://github.com/YOUR-USERNAME/dakboard-kiosk-launcher.git
cd dakboard-kiosk-launcher
```

Create your local config:

```bash
cp dakboard.env.example dakboard.env
```

Edit `dakboard.env`:

```bash
nano dakboard.env
```

Set your private DAKboard URL:

```bash
DAKBOARD_URL="https://your-private-dakboard-url-here"
```

Make the launchers executable:

```bash
chmod +x Start-DAKboard.command Stop-DAKboard.command
```

Run:

```bash
./Start-DAKboard.command
```

## Put Launchers On The Desktop

From inside the repository folder:

```bash
cp Start-DAKboard.command ~/Desktop/
cp Stop-DAKboard.command ~/Desktop/
cp dakboard.env ~/Desktop/
chmod +x ~/Desktop/Start-DAKboard.command ~/Desktop/Stop-DAKboard.command
```

Then Riley can double-click:

```text
Start-DAKboard.command
```

and stop it with:

```text
Stop-DAKboard.command
```

## Configure The External Monitor Position

Edit `dakboard.env`:

```bash
nano dakboard.env
```

Default:

```bash
WINDOW_X=1440
WINDOW_Y=0
WINDOW_WIDTH=1440
WINDOW_HEIGHT=900
```

If the external monitor is to the **right** of the MacBook display, `WINDOW_X` is usually the width of the MacBook display.

Try one of these:

```bash
WINDOW_X=1440
WINDOW_X=1512
WINDOW_X=1728
```

If the external monitor is to the **left** of the MacBook display, try:

```bash
WINDOW_X=-1440
```

Keep the external monitor size as:

```bash
WINDOW_WIDTH=1440
WINDOW_HEIGHT=900
```

## How To Exit Kiosk Mode

Try these in order.

### Option 1: Quit Chrome

Press:

```text
Command + Q
```

### Option 2: Force Quit

Press:

```text
Option + Command + Esc
```

Select **Google Chrome**, then click **Force Quit**.

### Option 3: Use The Stop Script

Double-click:

```text
Stop-DAKboard.command
```

or run:

```bash
./Stop-DAKboard.command
```

### Option 4: Kill The DAKboard Chrome Profile From Terminal

```bash
pkill -f ".dakboard-chrome-profile"
```

This targets only the dedicated DAKboard Chrome profile.

### Last Resort

If Chrome is stuck and the keyboard shortcuts do not work:

1. Disconnect the external monitor
2. Use **Option + Command + Esc**
3. Force Quit Chrome

## Why A Separate Chrome Profile?

The launcher uses:

```text
~/.dakboard-chrome-profile
```

This keeps DAKboard separate from normal Chrome tabs, cookies, extensions, and school/programming work.

## Security Note

Do not commit `dakboard.env`.

It contains the private DAKboard URL and is intentionally ignored by git.

## Files

```text
Start-DAKboard.command   Opens DAKboard in Chrome kiosk mode
Stop-DAKboard.command    Stops the DAKboard Chrome profile
dakboard.env.example     Example local configuration
```

## License

MIT
