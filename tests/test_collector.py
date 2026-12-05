import importlib.util
import json
from pathlib import Path
import tempfile
import unittest

SCRIPT = Path(__file__).resolve().parents[1] / 'raspberry-pi/kiosk-display/collect-memory.py'
spec = importlib.util.spec_from_file_location('collector', SCRIPT)
collector = importlib.util.module_from_spec(spec)
spec.loader.exec_module(collector)

class CollectorTests(unittest.TestCase):
    def test_profile_records_memory_and_flags_without_urls(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / 'meminfo').write_text('MemAvailable: 123 kB\nSwapFree: 4 kB\n')
            (root / 'vmstat').write_text('oom_kill 2\npswpout 3\n')
            proc = root / '42'; proc.mkdir(); (proc / 'fd').mkdir()
            (proc / 'comm').write_text('chromium-browse\n')
            (proc / 'cmdline').write_bytes(b'chromium\0--force-renderer-accessibility\0--disable-renderer-accessibility\0--kiosk\0https://private.invalid/?token=fixture\0')
            (proc / 'status').write_text('VmRSS: 100 kB\nVmSwap: 2 kB\nThreads: 4\n')
            (proc / 'smaps_rollup').write_text('Pss: 80 kB\nPrivate_Dirty: 20 kB\n')
            result = collector.sample(root)
            self.assertEqual(result['processes'][0]['Pss'], 80)
            self.assertTrue(result['processes'][0]['flags']['disabled_accessibility'])
            self.assertNotIn('private.invalid', json.dumps(result))
            self.assertNotIn('token', json.dumps(result))

    def test_extension_inventory_does_not_copy_profile_data(self):
        with tempfile.TemporaryDirectory() as directory:
            p = Path(directory) / 'Preferences'
            p.write_text(json.dumps({'homepage': 'https://private.invalid', 'extensions': {'settings': {'abc': {'state': 1, 'manifest': {'name': 'Fixture', 'version': '1'}, 'private_data': 'secret'}}}}))
            result = collector.extension_metadata(p)
            self.assertEqual(result[0]['name'], 'Fixture')
            self.assertNotIn('secret', json.dumps(result))
            self.assertNotIn('private.invalid', json.dumps(result))

if __name__ == '__main__':
    unittest.main()
