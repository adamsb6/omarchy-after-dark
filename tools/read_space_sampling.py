from pathlib import Path
import struct,json,hashlib,argparse
parser=argparse.ArgumentParser(description='Decode native coordinate-coded DIB/DDB sampling planes.')
parser.add_argument('binary',type=Path);parser.add_argument('--frames',default='14,14',help='Comma-separated frame counts per actor, e.g.3,1 for Warp/Nomad')
args=parser.parse_args();frames=[int(n)for n in args.frames.split(',')];assert len(frames)==2 and all(1<=n<=64 for n in frames)
p=args.binary;raw=p.read_bytes();assert raw[:8]==b'SPACEZ03' and raw[-8:]==b'COMPLETE';at=16;rows=[]
while at<len(raw)-8:
 actor,mask,axis,plane,frame,w,h,depth,stride,nlo,nhi,count=struct.unpack_from('<12H',raw,at);at+=24;n=nlo+(nhi<<16);palette=[list(raw[at+4*i:at+4*i+4])for i in range(256)];at+=1024;bits=raw[at:at+n];at+=n;samples=[]
 for i in range(count):
  x,y,c=struct.unpack_from('<2HI',raw,at);at+=8;assert c>>24==0;samples.append([x,y,[c&255,c>>8&255,c>>16&255]])
 assert depth in[1,8]and n==stride*h
 def index(x,y,flip):
  row=h-1-y if flip else y
  return (bits[row*stride+x//8]>>(7-x%8))&1 if depth==1 else bits[row*stride+x]
 valid=[flip for flip in[0,1]if all(palette[index(x,y,flip)][:3]==rgb for x,y,rgb in samples)];assert valid,(actor,mask,axis,plane,frame)
 flip=valid[0];codes=[]
 for y in range(h):
  for x in range(w):
   rgb=palette[index(x,y,flip)][:3];assert rgb[0]==rgb[1]==rgb[2];assert rgb[0]%(255 if mask else 17)==0
   codes.append(rgb[0]//(255 if mask else 17))
 rows.append(dict(actor=actor,mask=mask,axis=axis,plane=plane,frame=frame,width=w,height=h,codes=codes,samples=samples))
assert at==len(raw)-8;maps=[]
for actor in range(2):
 for mask in range(2):
  for frame in range(frames[actor]):
   record=dict(actor=actor,mask=mask,frame=frame)
   for axis in range(2):
    planes=sorted([r for r in rows if(r['actor'],r['mask'],r['axis'],r['frame'])==(actor,mask,axis,frame)],key=lambda r:r['plane']);w=planes[0]['width'];h=planes[0]['height'];values=[sum(row['codes'][i]<<(row['plane']*(1 if mask else 4)) for row in planes)for i in range(w*h)]
    if axis:
     v=[values[y*w]for y in range(h)];assert values==[y for y in v for _ in range(w)]
    else:v=values[:w];assert values==v*h
    record['y'if axis else'x']=v
   record.update(width=w,height=h);maps.append(record)
result=dict(binarySha256=hashlib.sha256(raw).hexdigest(),caps=list(struct.unpack_from('<4H',raw,8)),records=len(rows),calibrations=sum(len(r['samples'])for r in rows),maps=maps);p.with_suffix('.json').write_text(json.dumps(result,indent=2)+'\n');print(result['records'],result['calibrations'],len(maps),'separable per-frame maps')
