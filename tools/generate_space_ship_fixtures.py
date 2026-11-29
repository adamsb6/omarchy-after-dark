#!/usr/bin/env python3
"""Reproduce Space actor fixtures with original instructions and explicit services.

Native trajectory observations are read from their separate immutable proof
record; they are never regenerated from the port under test.
"""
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


def raw(row): return bytes.fromhex(row['state'])


def spawn(row):
    s = raw(row)
    return dict(rect=list(struct.unpack_from('<4h', s, 0x28)), vx=struct.unpack_from('<i', s, 0x74)[0],
        vy=struct.unpack_from('<i', s, 0x78)[0], active=struct.unpack_from('<h', s, 0x6e)[0],
        flip=struct.unpack_from('<h', s, 0x88)[0], verticalFlip=struct.unpack_from('<h', s, 0x96)[0],
        deadline=struct.unpack_from('<I', s, 0x92)[0])


def physics(row):
    s = raw(row)
    return dict(ready=struct.unpack_from('<h', s, 0x6c)[0], active=struct.unpack_from('<h', s, 0x6e)[0],
        rect=list(struct.unpack_from('<4h', s, 0x28)), vx=struct.unpack_from('<i', s, 0x74)[0],
        vy=struct.unpack_from('<i', s, 0x78)[0], ax=struct.unpack_from('<i', s, 0x7c)[0],
        ay=struct.unpack_from('<i', s, 0x80)[0], period=struct.unpack_from('<I', s, 0x84)[0],
        deadline=struct.unpack_from('<I', s, 0x92)[0])


def main():
    parser = argparse.ArgumentParser(description=__doc__); parser.add_argument('source', type=Path)
    parser.add_argument('--output', type=Path, required=True); args = parser.parse_args()
    with tempfile.TemporaryDirectory(prefix='space-ships-oracle-') as directory:
        jobs = []; directory = Path(directory)
        for factory in [4, 5, 6, 7, 9, 10]:
            jobs.extend((f'spawn-{factory}-{seed}', ['--ship', str(factory), '--seed', str(seed), '--ticks', '0']) for seed in [0, 1, 42, 1992, 65535])
            jobs.append((f'motion-{factory}', ['--ship', str(factory), '--seed', '1992']))
        for factory in [4, 5, 6, 7, 9, 10, 11]:
            jobs.extend((f'reject-{factory}-{reject}', ['--ship', str(factory), '--reject', str(reject), '--ticks', '0']) for reject in [1, 3, 4])
        jobs.extend((f'nomad-{seed}', ['--ship', '11', '--seed', str(seed), '--ticks', '501', '--draw']) for seed in [0, 1, 42, 1992, 65535])
        jobs.extend((name, ['--'+name]) for name in ['maximum', 'constructors', 'chooser', 'sine'])
        def run(job):
            name, options = job; output = directory/(name+'.json')
            result = subprocess.run([sys.executable, str(ROOT/'tools/trace_space_ships.py'), str(args.source), '--output', str(output), *options], capture_output=True, text=True)
            if result.returncode: raise RuntimeError(name+'\n'+result.stdout+result.stderr)
            return name, json.loads(output.read_text())
        with ThreadPoolExecutor(max_workers=4) as pool: records = dict(pool.map(run, jobs))
    spawns = []; rejected = []; motions = []; nomads = []
    for name, record in records.items():
        if name.startswith(('spawn-', 'reject-')):
            entry = dict(factory=record['ship'], seed=record['beforeSpawn']['seed'], initial=spawn(record['beforeSpawn']),
                expected=spawn(record['initial']), afterSeed=record['initial']['seed'])
            if name.startswith('reject-'): entry['reject'] = record['reject']; rejected.append(entry)
            else: spawns.append(entry)
        elif name.startswith('motion-'):
            motions.append(dict(factory=record['ship'], initial=physics(record['initial']),
                rows=[dict(at=row['at'], state=physics(row)) for row in record['rows']]))
        elif name.startswith('nomad-'):
            path = bytes.fromhex(record['initial']['path']); rows = []
            for row in record['rows']:
                s = raw(row); rows.append(dict(at=row['at'], active=struct.unpack_from('<h', s, 0x6e)[0],
                    rect=list(struct.unpack_from('<4h', s, 0x28)), step=struct.unpack_from('<h', s, 0x78)[0],
                    lamps=[list(struct.unpack_from('<3H', s, 0x92+6*i)) for i in range(5)],
                    deadline=struct.unpack_from('<I', s, 0x8e)[0], seed=row['seed']))
            nomads.append(dict(seed=record['beforeSpawn']['seed'], initialRect=list(struct.unpack_from('<4h', raw(record['beforeSpawn']), 0x28)),
                spawnSeed=record['initial']['seed'], spawnRect=list(struct.unpack_from('<4h', raw(record['initial']), 0x28)),
                path=dict(start=list(struct.unpack_from('<2h', path, 4)), end=list(struct.unpack_from('<2h', path, 8)), steps=struct.unpack_from('<I', path, 20)[0]), rows=rows))
    native = json.loads((ROOT/'docs/star-trek-space-ships.json').read_text())['trajectory']['qualifiedFrames']
    fixture = dict(sourceHashes=HASHES, spawns=spawns, rejected=rejected, motions=motions, nomad=nomads,
        chooser=records['chooser'], constructors=records['constructors'], maximum=records['maximum']['maximum'],
        sine=records['sine'], nativeNomad=native)
    args.output.write_text(json.dumps(fixture, separators=(',', ':'))+'\n')
    print('Original Space:', len(jobs), 'bounded source profiles;', len(native), 'independent native positions retained')


if __name__ == '__main__': main()
