#!/usr/bin/env python3
"""Execute complete original three-actor Warp lifecycles; preserve every state."""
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


def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('source',type=Path);parser.add_argument('--output',type=Path,required=True);args=parser.parse_args()
    jobs=[(seed,reject,w,h,period)for seed in[0,1,42,1992,65535]for reject in[0,5]for w,h in[(640,480),(640,360),(1280,720)]for period in[20,50]]
    with tempfile.TemporaryDirectory(prefix='space-warp-source-')as directory:
        def run(job):
            seed,reject,w,h,period=job;output=Path(directory)/('-'.join(map(str,job))+'.json')
            result=subprocess.run([sys.executable,str(ROOT/'tools/trace_space_ships.py'),str(args.source),'--ship','3','--lifecycle','--ticks','2001','--seed',str(seed),'--reject',str(reject),'--width',str(w),'--height',str(h),'--tick-ms',str(period),'--output',str(output)],capture_output=True,text=True)
            if result.returncode:raise RuntimeError(str(job)+'\n'+result.stderr)
            record=json.loads(output.read_text());record['period']=period
            record['rows']=[[row[0],row[1]is not None,*row[2:]]for row in record['rows']]
            return record
        with ThreadPoolExecutor(max_workers=4)as pool:profiles=list(pool.map(run,jobs))
    data=json.dumps(dict(sourceHashes=HASHES,profiles=profiles),separators=(',',':')).encode()+b'\n'
    args.output.write_bytes(gzip.compress(data,mtime=0))
    print(len(profiles),'original profiles',sum(len(p['rows'])for p in profiles)*3,'actor states',len(data),'uncompressed bytes')


if __name__=='__main__':main()
