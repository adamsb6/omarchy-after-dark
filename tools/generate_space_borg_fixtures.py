#!/usr/bin/env python3
"""Record original Borg component lifecycles, including retries and respawns."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path
import struct
import subprocess
import sys
import tempfile
from adspace_ships import HASHES

ROOT = Path(__file__).resolve().parents[1]


def state(row):
    data = bytes.fromhex(row['state'])
    return [row['seed'], struct.unpack_from('<h', data, 0x6e)[0], struct.unpack_from('<h', data, 0x80)[0],
        struct.unpack_from('<I', data, 0x78)[0], *struct.unpack_from('<2h', data, 0x7c),
        *struct.unpack_from('<4h', data, 0x28), *struct.unpack_from('<4h', data, 0x14)]


def main():
    parser = argparse.ArgumentParser(description=__doc__); parser.add_argument('source', type=Path)
    parser.add_argument('--output', type=Path, required=True); args = parser.parse_args()
    jobs = [(seed, width, height, 0) for seed in [0, 1, 42, 1992, 65535]
            for width, height in [(640, 480), (640, 360), (1280, 720)]]
    jobs += [(seed, 640, 480, reject) for seed in [0, 1, 42, 1992, 65535] for reject in [1, 3, 4]]
    with tempfile.TemporaryDirectory(prefix='space-borg-oracle-') as directory:
        def run(job):
            seed, width, height, reject = job; output = Path(directory)/('-'.join(map(str, job))+'.json')
            result = subprocess.run([sys.executable, str(ROOT/'tools/trace_space_ships.py'), str(args.source),
                '--ship', '8', '--lifecycle', '--ticks', '2000', '--tick-ms', '100', '--seed', str(seed),
                '--width', str(width), '--height', str(height), '--reject', str(reject), '--output', str(output)],
                capture_output=True, text=True)
            if result.returncode: raise RuntimeError(str(job)+'\n'+result.stderr)
            record = json.loads(output.read_text())
            return dict(seed=seed, viewport=[width, height], reject=reject, initial=state(record['initial']),
                jitter=record['jitter'], rows=[[r['at'], r['spawnActive'], *state(r)] for r in record['rows']])
        with ThreadPoolExecutor(max_workers=4) as pool: profiles = list(pool.map(run, jobs))
    args.output.write_text(json.dumps(dict(sourceHashes=HASHES, profiles=profiles), separators=(',', ':'))+'\n')
    print(len(profiles), 'original Borg profiles;', sum(len(p['rows']) for p in profiles), 'updates')


if __name__ == '__main__': main()
