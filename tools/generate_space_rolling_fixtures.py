#!/usr/bin/env python3
"""Execute the original rolling ship, invisible target and full respawn lifecycle."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import gzip
import json
from pathlib import Path
import subprocess
import sys
import tempfile
from adspace_ships import HASHES
ROOT=Path(__file__).resolve().parents[1]
JOBS=[(1992,640,480,50,6001)]+[(s,640,480,50,3001)for s in[0,1,42,65535]]+[
    (1992,640,360,50,3001),(1992,1280,720,50,3001),(42,640,480,20,5201)]


def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('source',type=Path);parser.add_argument('--output',type=Path,required=True);args=parser.parse_args()
    with tempfile.TemporaryDirectory(prefix='space-rolling-source-')as directory:
        def run(job):
            seed,w,h,period,ticks=job;output=Path(directory)/('-'.join(map(str,job))+'.json')
            subprocess.run([sys.executable,str(ROOT/'tools/trace_space_ships.py'),str(args.source),'--ship','2','--lifecycle','--ticks',str(ticks),'--seed',str(seed),'--width',str(w),'--height',str(h),'--tick-ms',str(period),'--output',str(output)],check=True)
            return json.loads(output.read_text())
        with ThreadPoolExecutor(max_workers=2)as pool:profiles=list(pool.map(run,JOBS))
        rotation=Path(directory)/'rotation.json'
        subprocess.run([sys.executable,str(ROOT/'tools/trace_space_ships.py'),str(args.source),'--ship','2','--lifecycle','--rolling-rotation','--output',str(rotation)],check=True)
        math=Path(directory)/'math.json'
        subprocess.run([sys.executable,str(ROOT/'tools/trace_space_ships.py'),str(args.source),'--rolling-math','--output',str(math)],check=True)
        data=dict(sourceHashes=HASHES,profiles=profiles,rotations=json.loads(rotation.read_text()),math=json.loads(math.read_text()))
    args.output.write_bytes(gzip.compress((json.dumps(data,separators=(',',':'))+'\n').encode(),mtime=0))
    print(len(profiles),'original lifecycle profiles',sum(len(p['rows'])for p in profiles),'callbacks',len(data['rotations']),'rotation cases')


if __name__=='__main__':main()
