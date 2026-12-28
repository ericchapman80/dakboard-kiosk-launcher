import importlib.util
from pathlib import Path
import unittest

path = Path(__file__).resolve().parents[1] / 'raspberry-pi/kiosk-display/memory-guard.py'
spec = importlib.util.spec_from_file_location('guard', path)
guard = importlib.util.module_from_spec(spec)
spec.loader.exec_module(guard)

class GuardTests(unittest.TestCase):
    def snapshot(self, pss=100, available=500, pid=42):
        return {'processes': [{'pid': pid, 'role': 'browser', 'Pss': pss * 1024}],
                'memory': {'MemAvailable': available * 1024}}

    def test_requires_two_independent_high_samples(self):
        state, restart, _ = guard.evaluate(self.snapshot(310), {}, 10000)
        self.assertFalse(restart)
        unchanged, restart, _ = guard.evaluate(self.snapshot(310), state, 10001)
        self.assertFalse(restart)
        self.assertEqual(unchanged['breaches'], 1)
        _, restart, _ = guard.evaluate(self.snapshot(310), state, 10060)
        self.assertTrue(restart)

    def test_pid_change_normal_sample_and_cooldown_prevent_restart(self):
        state, _, _ = guard.evaluate(self.snapshot(310), {}, 10000)
        for snap in [self.snapshot(310, pid=43), self.snapshot(100)]:
            _, restart, _ = guard.evaluate(snap, state, 10060)
            self.assertFalse(restart)
        state['last_restart'] = 10000
        _, restart, _ = guard.evaluate(self.snapshot(310), state, 10060)
        self.assertFalse(restart)

    def test_unrelated_low_memory_does_not_restart_small_browser(self):
        state = {}
        for now in [10000, 10060]:
            state, restart, _ = guard.evaluate(self.snapshot(100, 50), state, now)
            self.assertFalse(restart)

    def test_pressure_can_trigger_before_main_limit(self):
        snap = self.snapshot(200, 80)
        snap['processes'].append({'pid': 43, 'role': 'renderer', 'Pss': 200 * 1024})
        state, _, _ = guard.evaluate(snap, {}, 10000)
        _, restart, _ = guard.evaluate(snap, state, 10060)
        self.assertTrue(restart)

    def test_missing_pss_or_browser_does_not_trigger(self):
        for processes in [[], [{'pid': 42, 'role': 'browser'}]]:
            _, restart, _ = guard.evaluate({'processes': processes, 'memory': {}}, {'breaches': 10}, 10000)
            self.assertFalse(restart)

if __name__ == '__main__':
    unittest.main()
