from pathlib import Path
import struct,json,hashlib,sys
from PIL import Image
p=Path(sys.argv[1]);raw=p.read_bytes();assert raw[:8]==b'SPACEZ03'and raw[-8:]==b'COMPLETE';at=16;rows=[]
while at<len(raw)-8:
 head=struct.unpack_from('<12H',raw,at);at+=24;actor,mask,twin,memory,frame,w,h,depth,stride,nlo,nhi,count=head;n=nlo+(nhi<<16);palette=[list(raw[at+4*i:at+4*i+4])for i in range(256)];at+=1024;bits=raw[at:at+n];at+=n;samples=[]
 for i in range(count):
  x,y,color=struct.unpack_from('<2HI',raw,at);at+=8;assert color>>24==0;samples.append([x,y,[color&255,(color>>8)&255,(color>>16)&255]])
 assert depth in[1,8]and n==stride*h
 def index(x,y,flip):
  r=h-1-y if flip else y
  return(bits[r*stride+x//8]>>(7-x%8))&1 if depth==1 else bits[r*stride+x]
 valid=[flip for flip in[0,1]if all(palette[index(x,y,flip)][:3]==rgb for x,y,rgb in samples)]
 if not valid:
  print('FAILED CALIBRATION',head)
  for flip in[0,1]:print(flip,[(x,y,rgb,palette[index(x,y,flip)][:3])for x,y,rgb in samples if palette[index(x,y,flip)][:3]!=rgb][:8])
  raise SystemExit(1)
 flip=valid[0];pixels=[tuple(palette[index(x,y,flip)][:3])for y in range(h)for x in range(w)];im=Image.new('RGB',(w,h));im.putdata(pixels);name=f'{p.stem}-{actor}-{mask}-{twin}-{memory}-{frame}.png';im.save(p.parent/name)
 rows.append(dict(actor=actor,mask=mask,twin=twin,memory=memory,frame=frame,width=w,height=h,depth=depth,stride=stride,bottomUp=bool(flip),bits=bits.hex(),palette=palette,samples=samples,file=name,rgbSha256=hashlib.sha256(im.tobytes()).hexdigest(),pixels=pixels))
assert at==len(raw)-8
axes={}
for axis in[0,1]:
 planes=sorted([r for r in rows if r['actor']==2 and r['twin']==axis],key=lambda r:r['memory']);assert len(planes)==(5 if axis else 7);codes=[0]*(62*22)
 for bit,r in enumerate(planes):
  assert all(c in[(0,0,0),(255,255,255)]for c in r['pixels'])
  for i,c in enumerate(r['pixels']):codes[i]|=(c[0]!=0)<<bit
 if axis:
  values=[codes[y*62]for y in range(22)];assert codes==[v for v in values for _ in range(62)];axes['y']=values
 else:values=codes[:62];assert codes==values*22;axes['x']=values
for r in rows:del r['pixels']
result=dict(binarySha256=hashlib.sha256(raw).hexdigest(),caps=list(struct.unpack_from('<4H',raw,8)),axes=axes,records=rows);p.with_suffix('.json').write_text(json.dumps(result,separators=(',',':'))+'\n');print('Native indexed records',len(rows),'calibrations',sum(len(r['samples'])for r in rows),'axes',axes)
