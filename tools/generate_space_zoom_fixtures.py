#!/usr/bin/env python3
"""Recover both original zoom loaders/controllers without claiming GDI pixels."""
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


def normalize(row, geometries):
    data, loader, bank = (bytes.fromhex(row[key]) for key in ['state', 'loader', 'frames'])
    geometry = [list(struct.unpack_from('<4h', bank, i*12+4)) for i in range(14)]
    if geometry not in geometries: geometries.append(geometry)
    return [row['seed'], *struct.unpack_from('<2h', data, 0x6c), struct.unpack_from('<h', data, 0x78)[0],
        struct.unpack_from('<I', data, 0x7a)[0], *struct.unpack_from('<2h', data, 0x7e),
        struct.unpack_from('<h', loader, 8)[0], struct.unpack_from('<h', loader, 10)[0],
        struct.unpack_from('<h', loader, 12)[0], struct.unpack_from('<h', loader, 6)[0],
        *struct.unpack_from('<4h', data, 0x28), geometries.index(geometry)]


def main():
    parser = argparse.ArgumentParser(description=__doc__); parser.add_argument('source', type=Path)
    parser.add_argument('--output', type=Path, required=True); args = parser.parse_args()
    jobs = [(factory, memory, seed, w, h) for factory in [0, 1] for memory in [0, 1]
        for seed in [0, 1, 42, 1992, 65535] for w, h in [(640, 480), (640, 360), (1280, 720)]]
    with tempfile.TemporaryDirectory(prefix='space-zoom-oracle-') as directory:
        def run(job):
            factory, memory, seed, w, h = job; output = Path(directory)/('-'.join(map(str, job))+'.json')
            result = subprocess.run([sys.executable, str(ROOT/'tools/trace_space_ships.py'), str(args.source),
                '--ship', str(factory), '--memory', str(memory), '--lifecycle', '--draw', '--ticks', '1001',
                '--seed', str(seed), '--width', str(w), '--height', str(h), '--output', str(output)], capture_output=True, text=True)
            if result.returncode: raise RuntimeError(str(job)+'\n'+result.stderr)
            record = json.loads(output.read_text()); geometries = []; initial = normalize(record['initial'], geometries)
            return dict(factory=factory, memory=memory, seed=seed, viewport=[w, h], initial=initial,
                rows=[[row['at'], row['spawnActive'], *normalize(row, geometries)] for row in record['rows']], geometries=geometries)
        with ThreadPoolExecutor(max_workers=4) as pool: profiles = list(pool.map(run, jobs))
    args.output.write_text(json.dumps(dict(sourceHashes=HASHES, profiles=profiles), separators=(',', ':'))+'\n')
    print(len(profiles), 'original zoom profiles;', sum(len(p['rows']) for p in profiles), 'callbacks; GDI raster outside this fixture')


if __name__ == '__main__': main()
