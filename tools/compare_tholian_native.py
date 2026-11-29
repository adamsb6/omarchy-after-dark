#!/usr/bin/env python3
"""Compare shipped Tholian banks with read-only original Windows evidence.

The native bank JSON is decoded from the isolated Win16 probe. Guest captures
are optional private inputs; no capture, original executable or media is copied
into the repository. Logical GetPixel colors and physical DAC colors are separate.
"""
import argparse
import hashlib
import json
import struct
from pathlib import Path
from PIL import Image

ROOT=Path(__file__).resolve().parents[1]
PROOF=ROOT/'docs/star-trek-tholian-ships.json'


def prepare_inputs(source,output):
    from adextract import extract
    from adstartrek import bitmap_data,resource_classes
    from adtholian import tholian_data
    source,output=Path(source),Path(output);tholian_data(source)
    _,colors=extract(source/'ST_SVGA.DLL');_,masks=extract(source/'ST_MASKS.DLL')
    colors,masks=bitmap_data(colors),bitmap_data(masks)
    color=lambda rid:next(row for row in colors[rid]if row[2]==4)
    mask=lambda rid:next(row for row in masks[rid]if row[2]==1)
    ship,image,_=color(2404)
    files={'ship.bmp':ship.data,'mask.bmp':mask(2404)[0].data,
        'horiz.bmp':color(2405)[0].data,'hormsk.bmp':mask(2405)[0].data}
    # Independent BI_RGB twin retains every original palette index and header
    # field, replacing only compressed pixels, compression and byte lengths.
    width,height=image.size;stride=((width+1)//2+3)&~3;pixels=bytearray(stride*height)
    for y in range(height):
        for x in range(width):pixels[(height-1-y)*stride+x//2]|=image.getpixel((x,y))<<(4 if x%2==0 else 0)
    offset=struct.unpack_from('<I',ship.data,10)[0];raw=bytearray(ship.data[:offset])+pixels
    struct.pack_into('<I',raw,2,len(raw));struct.pack_into('<I',raw,30,0);struct.pack_into('<I',raw,34,len(pixels))
    files['shipraw.bmp']=bytes(raw)
    _,module=extract(source/'THOLIAN.AD');classes=resource_classes(module)
    files['pal2.pal']=next(r.data for r in module if classes.get(r.type)=='PAL'and r.id==2)
    expected=json.loads(PROOF.read_text())['nativeBank']['inputSha256']
    hashes={name:hashlib.sha256(data).hexdigest()for name,data in files.items()}
    if hashes!=expected:raise ValueError('Native probe input reproduction differs')
    output.mkdir(parents=True,exist_ok=True)
    for name,data in files.items():
        path=output/name
        if path.exists()and path.read_bytes()!=data:raise ValueError('Refusing conflicting probe input '+name)
        path.write_bytes(data)
    return hashes


def read_bank(path):
    raw=Path(path).read_bytes()
    if raw.startswith(b'{'):return json.loads(raw)
    if raw[:8]!=b'BANKREP1'or raw[-8:]!=b'COMPLETE':raise ValueError('Incomplete native bank probe')
    caps=list(struct.unpack_from('<4H',raw,8))
    if caps[:2]!=[8,1]:raise ValueError('Expected native8bit bitmap driver')
    at=16;cases=[]
    while at<len(raw)-8:
        kind,a,b,c,stride,height,bpp,length=struct.unpack_from('<8H',raw,at);at+=16
        if kind not in [7,8,9,10,11]or length>4096 or height>55:raise ValueError('Unqualified native bank record')
        bits=raw[at:at+length];at+=length
        row=dict(kind=kind,a=a,b=b,c=c,stride=stride,height=height,bpp=bpp,length=length,bits=bits.hex())
        if kind in [7,9,10]:
            count=stride*height;row['pixels']=list(struct.unpack_from('<'+'I'*count,raw,at));at+=count*4
        cases.append(row)
    if at!=len(raw)-8 or len(cases)!=5:raise ValueError('Incomplete native bank records')
    return dict(caps=caps,cases=cases,resultSHA256=hashlib.sha256(raw).hexdigest())


def bank_image(record,color_kind,mask_kind):
    color=next(row for row in record['cases']if row['kind']==color_kind)
    mask=next(row for row in record['cases']if row['kind']==mask_kind)
    width,height=color['stride'],color['height'];bits=bytes.fromhex(mask['bits']);pixels=[]
    for y in range(height):
        for x in range(width):
            value=color['pixels'][y*width+x]
            pixels.append((value&255,value>>8&255,value>>16&255,
                0 if bits[y*mask['stride']+x//8]&(128>>(x%8))else 255))
    image=Image.new('RGBA',(width,height));image.putdata(pixels);return image


def compare(bank,captures=None):
    proof=json.loads(PROOF.read_text());native=read_bank(bank)
    if bank_image(native,7,8).tobytes()!=bank_image(native,9,8).tobytes():raise ValueError('Original RLE4 and BI_RGB bank disagree')
    total=0
    for color,mask,file in [(7,8,'tholian-ship-0-3.png'),(10,11,'tholian-ship-0-1.png')]:
        expected=bank_image(native,color,mask);actual=Image.open(ROOT/'all/art/startrek/tholian-web'/file).convert('RGBA')
        if actual.size!=expected.size or actual.tobytes()!=expected.tobytes():raise ValueError('Native RGBA bank differs: '+file)
        total+=actual.width*actual.height
    compared=0
    if captures is not None:
        mapping={tuple(int(c)for c in key.split(',')):tuple(value)for key,value in proof['finiteNativeColours'].items()}
        for row in proof['nativeSamples']:
            path=Path(captures)/f'{row["frame"]:06d}.png'
            if hashlib.sha256(path.read_bytes()).hexdigest()!=row['frameSha256']:raise ValueError('Unqualified guest frame')
            native_frame=Image.open(path).convert('RGB');image=Image.open(ROOT/'all/art/startrek/tholian-web'/row['file']).convert('RGBA')
            left,top,_,_=row['rectangle']
            for y in range(image.height):
                for x in range(image.width):
                    rgba=image.getpixel((x,y))
                    if not rgba[3]:continue
                    if mapping[rgba[:3]]!=native_frame.getpixel((left+x,top+y)):raise ValueError('Native body differs: '+row['file'])
                    compared+=1
    return dict(bankPixels=total,bankRgbaDifferences=0,captureOpaquePixels=compared,captureDifferences=0)


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__);group=parser.add_mutually_exclusive_group(required=True)
    group.add_argument('--bank',type=Path);group.add_argument('--prepare-media',type=Path)
    parser.add_argument('--output-dir',type=Path);parser.add_argument('--captures',type=Path)
    args=parser.parse_args()
    if args.prepare_media and not args.output_dir:parser.error('--prepare-media requires --output-dir')
    print(json.dumps(prepare_inputs(args.prepare_media,args.output_dir)if args.prepare_media else compare(args.bank,args.captures)))
