import os
from pathlib import Path
import subprocess
import tempfile
import unittest

SCRIPT = Path(__file__).resolve().parents[1] / 'raspberry-pi/kiosk-display/kiosk.sh'

class LauncherTests(unittest.TestCase):
    def launch(self, **overrides):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            bindir = root / 'bin'; bindir.mkdir()
            for name in ['xset', 'curl', 'pgrep', 'unclutter']:
                p = bindir / name; p.write_text('#!/bin/sh\nexit 0\n'); p.chmod(0o755)
            p = bindir / 'xdotool'; p.write_text('#!/bin/sh\necho DAKboard\n'); p.chmod(0o755)
            browser = bindir / 'browser'
            browser.write_text('#!/bin/bash\nprintf "%s\\0" "$@" > "$ARGV_CAPTURE"\n'); browser.chmod(0o755)
            capture = root / 'argv'
            fixture_url = 'https://example.invalid/screen?token=fixture-only&label=two words'
            env = dict(os.environ, PATH=str(bindir) + ':' + os.environ['PATH'],
                       DAKBOARD_ENV=str(root / 'absent'), DAKBOARD_URL=fixture_url,
                       LOG_FILE=str(root / 'launcher.log'), CHROMIUM_BIN=str(browser),
                       ARGV_CAPTURE=str(capture), STARTUP_DELAY_SECONDS='0',
                       UNTITLED_RELOAD_SECONDS='0', CHROMIUM_ACCESSIBILITY='system',
                       CHROMIUM_EXTENSIONS='system', CHROMIUM_DEBUG_PORT='0')
            env.update(overrides)
            result = subprocess.run(['/bin/bash', str(SCRIPT)], env=env, capture_output=True, text=True, timeout=10)
            args = capture.read_bytes().decode().split('\0')[:-1] if capture.exists() else []
            self.assertNotIn(fixture_url, result.stdout + result.stderr)
            return result, args, fixture_url

    def test_default_preserves_launch(self):
        r, args, url = self.launch()
        self.assertEqual(r.returncode, 0)
        self.assertEqual(args, ['--noerrdialogs', '--disable-infobars', '--disable-gpu', '--kiosk', url])

    def test_accessibility_only_changes_one_flag(self):
        r, args, _ = self.launch(CHROMIUM_ACCESSIBILITY='off')
        self.assertEqual(r.returncode, 0)
        self.assertIn('--disable-renderer-accessibility', args)
        self.assertNotIn('--disable-extensions', args)
        self.assertFalse(any('remote-debugging' in a for a in args))

    def test_extension_trial_does_not_change_accessibility(self):
        r, args, _ = self.launch(CHROMIUM_EXTENSIONS='off')
        self.assertEqual(r.returncode, 0)
        self.assertIn('--disable-extensions', args)
        self.assertNotIn('--disable-renderer-accessibility', args)

    def test_debug_is_loopback_only(self):
        r, args, _ = self.launch(CHROMIUM_DEBUG_PORT='9222')
        self.assertEqual(r.returncode, 0)
        self.assertIn('--remote-debugging-address=127.0.0.1', args)
        self.assertIn('--remote-debugging-port=9222', args)

    def test_invalid_options_do_not_launch_browser(self):
        for key in ['CHROMIUM_ACCESSIBILITY', 'CHROMIUM_EXTENSIONS', 'CHROMIUM_DEBUG_PORT']:
            with self.subTest(key=key):
                r, args, _ = self.launch(**{key: 'invalid'})
                self.assertEqual(r.returncode, 64)
                self.assertEqual(args, [])

if __name__ == '__main__':
    unittest.main()
