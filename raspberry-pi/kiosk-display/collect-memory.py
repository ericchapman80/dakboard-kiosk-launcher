#!/usr/bin/env python3
"""Bounded, read-only browser profiling. Never records URLs or command lines."""
import argparse
import datetime
import json
import os
from pathlib import Path
import re
import signal
import threading
import time


def extension_metadata(preferences):
    try:
        data = json.loads(preferences.read_text())
        return sorted([{'id': key, 'name': value.get('manifest', {}).get('name'),
                        'version': value.get('manifest', {}).get('version'), 'state': value.get('state')}
                       for key, value in data.get('extensions', {}).get('settings', {}).items()], key=lambda x: x['id'])
    except (OSError, ValueError):
        return None


def sample(proc=Path('/proc')):
    out = {'kind': 'sample', 'time': datetime.datetime.now().astimezone().isoformat(), 'processes': []}
    out['memory'] = {line.split(':')[0]: int(line.split()[1])
                     for line in (proc / 'meminfo').read_text().splitlines()
                     if line.split(':')[0] in ['MemAvailable', 'SwapTotal', 'SwapFree', 'Dirty', 'Writeback']}
    out['vmstat'] = {line.split()[0]: int(line.split()[1])
                     for line in (proc / 'vmstat').read_text().splitlines()
                     if line.split()[0] in ['pswpin', 'pswpout', 'pgmajfault', 'oom_kill']}
    for p in proc.glob('[0-9]*'):
        try:
            name = (p / 'comm').read_text().strip()
            if name not in ['chromium-browse', 'node', 'Xorg']:
                continue
            item = {'pid': int(p.name), 'role': name}
            if name == 'chromium-browse':
                args = (p / 'cmdline').read_bytes().decode(errors='replace').replace('\0', ' ')
                match = re.search(r'--type=([a-z-]+)', args)
                item['role'] = match.group(1) if match else 'browser'
                if not match:
                    item['flags'] = {key: switch in args for key, switch in {
                        'forced_accessibility': '--force-renderer-accessibility',
                        'disabled_accessibility': '--disable-renderer-accessibility',
                        'disabled_extensions': '--disable-extensions',
                        'disabled_gpu': '--disable-gpu',
                        'debugging': '--remote-debugging-port'}.items()}
            for line in (p / 'status').read_text().splitlines():
                key = line.split(':')[0]
                if key in ['VmRSS', 'VmSwap', 'VmData', 'Threads']:
                    item[key] = int(line.split()[1])
            try:
                for line in (p / 'smaps_rollup').read_text().splitlines():
                    key = line.split(':')[0]
                    if key in ['Pss', 'Rss', 'Private_Clean', 'Private_Dirty', 'Anonymous', 'Swap']:
                        item[key] = int(line.split()[1])
            except OSError:
                pass
            try:
                item['fd_count'] = len(list((p / 'fd').iterdir()))
            except OSError:
                pass
            out['processes'].append(item)
        except (OSError, ValueError):
            continue
    return out


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--label', required=True)
    parser.add_argument('--hours', type=float, default=24)
    parser.add_argument('--interval', type=float, default=60)
    args = parser.parse_args()
    if not 0 < args.hours <= 48 or not 1 <= args.interval <= 3600:
        parser.error('hours must be >0 and <=48; interval must be 1..3600 seconds')
    os.umask(0o077)
    stop = threading.Event()
    for sig in [signal.SIGTERM, signal.SIGINT]:
        signal.signal(sig, lambda *_: stop.set())
    preferences = Path.home() / '.config/chromium/Default/Preferences'
    deadline = time.monotonic() + args.hours * 3600
    initial_extensions = extension_metadata(preferences)
    count = 0
    with args.output.open('x', buffering=1) as stream:
        stream.write(json.dumps({'kind': 'metadata', 'label': args.label,
                                 'extensions': initial_extensions}) + '\n')
        while not stop.is_set() and time.monotonic() < deadline:
            stream.write(json.dumps(sample(), separators=(',', ':')) + '\n')
            count += 1
            stop.wait(max(0, min(args.interval, deadline - time.monotonic())))
        final_extensions = extension_metadata(preferences)
        stream.write(json.dumps({'kind': 'finished', 'samples': count,
                                 'stopped_early': stop.is_set(),
                                 'extensions': final_extensions,
                                 'extension_metadata_changed': initial_extensions != final_extensions}) + '\n')
    print(json.dumps({'label': args.label, 'samples': count, 'completed': not stop.is_set(),
                      'extension_metadata_changed': initial_extensions != final_extensions}))


if __name__ == '__main__':
    main()
