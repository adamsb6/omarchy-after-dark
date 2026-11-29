#!/usr/bin/env python3
import sys,json,hashlib,argparse
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from trace_space_sky import SpaceSky,HASHES
parser=argparse.ArgumentParser(description='Regenerate original Space sky controller fixtures; optional Unicorn and original supplied media required.');parser.add_argument('source',type=Path);parser.add_argument('--output',type=Path,default=Path(__file__).resolve().parents[1]/'tests/fixtures/space-sky-source.json');args=parser.parse_args();source=args.source;profiles=[];layouts=[]
o=SpaceSky(source);initial=bytes(o.u.mem_read(o.obj,0x2b4))
for bits in range(256):
 hashes=[]
 for tail in range(8):
  o.u.mem_write(o.obj,initial);o.forced=(bits,tail);o.draws.clear();row=o.cloud();record=dict(copies=row['copies'],regions=row['state']['regions'],draws=o.draws[:]);encoded=json.dumps(record,separators=(',',':'));hashes.append(hashlib.sha256(encoded.encode()).hexdigest())
 layouts.append(hashes)
for seed in [0,1,1992,65535]:
 for width,height in [(320,320),(640,480),(1366,768)]:
  for nebulae in [0,1,3,10]:
   o=SpaceSky(source,seed,width,height,nebulae);initial=o.state();rows=[]
   while o.read(o.obj+4)==2:rows.append(o.cloud())
   profiles.append(dict(seed=seed,width=width,height=height,nebulae=nebulae,initial=initial,rows=rows))
o=SpaceSky(source)
while o.read(o.obj+4)==2:o.cloud()
starInitial=o.state(True);stars=[o.star()for _ in range(260)]
result=dict(sourceHashes=HASHES,cloudLayouts=layouts,profiles=profiles,starInitial=starInitial,starRects=[o.rect(o.obj+0x1d0+8*i)for i in range(24)],stars=stars)
args.output.write_text(json.dumps(result,separators=(',',':'))+'\n');print('Generated2048cloudlayout paths,48cloudprofiles and260starupdates')
