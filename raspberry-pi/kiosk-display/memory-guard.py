#!/usr/bin/env python3
"""Capture memory evidence and conditionally restart only the kiosk unit."""
import argparse
import datetime
import importlib.util
import json
import logging
from logging.handlers import RotatingFileHandler
import os
from pathlib import Path
import subprocess
import time

UNIT = 'dakboard-kiosk.service'
MAIN_LIMIT_KIB = 300 * 1024
LOW_AVAILABLE_KIB = 128 * 1024
CHROME_PRESSURE_KIB = 350 * 1024
COOLDOWN_SECONDS = 1800


def evaluate(snapshot, previous, now):
    browsers = [p for p in snapshot['processes'] if p['role'] == 'browser']
    state = dict(previous)
    if len(browsers) != 1 or 'Pss' not in browsers[0]:
        state.update(breaches=0, pid=None, last_checked=now)
        return state, False, 'browser absent or memory unreadable'
    browser = browsers[0]
    total = sum(p.get('Pss', 0) for p in snapshot['processes'] if p['role'] not in ['node', 'Xorg'])
    pressure = (snapshot['memory'].get('MemAvailable', LOW_AVAILABLE_KIB) < LOW_AVAILABLE_KIB
                and total >= CHROME_PRESSURE_KIB)
    high = browser['Pss'] >= MAIN_LIMIT_KIB or pressure
    same = state.get('pid') == browser['pid']
    # Repeated invocations in the same minute must not count as independent evidence.
    if same and now - state.get('last_checked', 0) < 30:
        return state, False, 'waiting for independent sample'
    breaches = (state.get('breaches', 0) if same else 0) + 1 if high else 0
    state.update(pid=browser['pid'], breaches=breaches, last_checked=now)
    ready = breaches >= 2 and now - state.get('last_restart', -COOLDOWN_SECONDS) >= COOLDOWN_SECONDS
    return state, ready, 'browser memory threshold' if high else 'within limits'


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--restart', action='store_true', help='enable guarded restart; otherwise inspect only')
    parser.add_argument('--state-dir', type=Path, default=Path('/var/lib/chap-kiosk-memory'))
    args = parser.parse_args()
    os.umask(0o077)
    spec = importlib.util.spec_from_file_location('collector', Path(__file__).with_name('collect-memory.py'))
    collector = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(collector)
    snapshot = collector.sample()
    # Scope every Chromium PID to the supervised service before making a decision.
    scoped = []
    for p in snapshot['processes']:
        if p['role'] in ['node', 'Xorg']:
            scoped.append(p)
            continue
        try:
            groups = Path('/proc', str(p['pid']), 'cgroup').read_text().splitlines()
            if any(line.split(':', 2)[-1].endswith('/' + UNIT) for line in groups):
                scoped.append(p)
        except OSError:
            pass
    snapshot['processes'] = scoped
    state_file = args.state_dir / 'state.json'
    try:
        previous = json.loads(state_file.read_text())
    except FileNotFoundError:
        previous = {}
    now = time.monotonic()
    boot = Path('/proc/sys/kernel/random/boot_id').read_text().strip()
    if previous.get('boot_id') != boot:
        previous = {'boot_id': boot}
    state, restart, reason = evaluate(snapshot, previous, now)
    summary = {'time': snapshot['time'], 'would_restart': restart, 'reason': reason,
               'pid': state.get('pid'), 'breaches': state.get('breaches'),
               'browser_pss_kib': next((p.get('Pss') for p in scoped if p['role'] == 'browser'), None),
               'mem_available_kib': snapshot['memory'].get('MemAvailable')}
    if not args.restart:
        print(json.dumps(summary))
        return
    args.state_dir.mkdir(mode=0o700, parents=True, exist_ok=True)
    if restart:
        logger = logging.getLogger('kiosk-memory')
        logger.setLevel(logging.INFO)
        handler = RotatingFileHandler(args.state_dir / 'events.jsonl', maxBytes=1048576, backupCount=2)
        handler.setFormatter(logging.Formatter('%(message)s'))
        logger.addHandler(handler)
        logger.info(json.dumps({'kind': 'pre_restart', 'reason': reason, 'snapshot': snapshot}))
        result = subprocess.run(['/bin/systemctl', 'restart', '--no-block', UNIT], capture_output=True, timeout=15)
        summary['restart_queued'] = result.returncode == 0
        logger.info(json.dumps({'kind': 'restart_result', **summary}))
        state.update(last_restart=now, breaches=0)
    temporary = state_file.with_suffix('.tmp')
    temporary.write_text(json.dumps(state))
    temporary.replace(state_file)
    print(json.dumps(summary))


if __name__ == '__main__':
    main()
