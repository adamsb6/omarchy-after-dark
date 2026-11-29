#!/usr/bin/env python3
"""Qualify finite Communications glyph sampling against private native GDI.

The checked-in sampler contains coordinates, never captured bitmap bytes. The
independent Win16 coordinate probes select original PICT rows; this compositor
rebuilds every glyph from the normal original-asset PNGs. Guest probes/captures
remain private. A glyph-body match does not qualify the complete saver state,
its monochrome logo/DC state, random trajectory or audiovisual timing.
"""
import argparse
import hashlib
import json
from pathlib import Path
import struct
from PIL import Image,ImageChops,ImageOps

ROOT=Path(__file__).resolve().parents[1]
ART=ROOT/'all/art/startrek/communications'
TABLE=ROOT/'tools/startrek-comms-gdi.json'
POSE=ROOT/'tests/fixtures/comms-zap-native-gold-pose.json'
CAPTURE=Path('captures/star-trek-1992/communications/cirrus256-bitmap/zap-klingon-30/take-001/frames/000025.png')
PROBE=Path('driver-media/comms-gdi-probe/native-comms-art.bin')


def compose_atlas():
    table=json.loads(TABLE.read_text())['klingon'];out=Image.new('L',(table['offsets'][-1],table['height']))
    for index,record in enumerate(table['sampling']):
        with Image.open(ART/(str(record['glyph'])+'.png'))as image:source=image.convert('L')
        if source.size!=(record['width'],record['height'])or len(record['y'])!=table['height']:
            raise ValueError('Original Klingon glyph/sampler bounds changed')
        for y,sy in enumerate(record['y']):
            if not 0<=sy<source.height:raise ValueError('Coordinate probe selected an invalid source row')
            out.paste(source.crop((0,sy,source.width,sy+1)),(table['offsets'][index],y))
    return out


def compose_gold():
    pose=json.loads(POSE.read_text());atlas=ImageOps.invert(compose_atlas());out=Image.new('L',(pose['width'],pose['height']))
    for copy in pose['copies']:
        left,top,right,bottom=copy['rect'];tile=atlas.crop(copy['source'])
        if tile.size!=(right-left,bottom-top):raise ValueError('Native Klingon pose must not scale the source copy')
        out.paste(tile,(left,top))
    return out


def read_probe(path):
    raw=path.read_bytes()
    if len(raw)>65536 or raw[:8]!=b'COMMSAR1'or raw[-8:]!=b'COMPLETE':raise ValueError('Incomplete or unbounded native Comms probe')
    caps=struct.unpack_from('<4H',raw,8)
    if caps[:2]!=(8,1):raise ValueError('Native sampler is qualified for the original8-bit reference profile only')
    at=16;cases=[]
    while at<len(raw)-8:
        kind,a,b,c,stride,height,bpp,length=struct.unpack_from('<8H',raw,at);at+=16
        if kind not in [5,6,12,13]or bpp!=1 or not 0<stride<=128 or not 0<height<=128 or length!=stride*height:
            raise ValueError('Unexpected native primitive record')
        bits=raw[at:at+length];at+=length
        if len(bits)!=length:raise ValueError('Truncated native primitive pixels')
        cases.append(dict(kind=kind,a=a,b=b,c=c,stride=stride,height=height,bits=bits))
    if at!=len(raw)-8 or len(cases)!=14:raise ValueError('Unexpected native primitive record count')
    return raw,caps,cases


def mono(case,width):
    if width>case['stride']*8:raise ValueError('Native scanline is narrower than its visible pixels')
    out=Image.new('L',(width,case['height']));out.putdata([255 if case['bits'][y*case['stride']+x//8]&(0x80>>(x%8))else 0
        for y in range(case['height'])for x in range(width)])
    return out


def different(a,b):
    if a.size!=b.size:raise ValueError('Native/compositor dimensions differ')
    return sum(value!=0 for value in ImageChops.difference(a,b).get_flattened_data())


def qualify(reference):
    raw,caps,cases=read_probe(reference/PROBE);table=json.loads(TABLE.read_text())
    find=lambda kind,a:next(c for c in cases if(c['kind'],c['a'])==(kind,a))
    atlas=compose_atlas();glyph=mono(find(6,281),281)
    if different(atlas,glyph):raise ValueError('Original rebuilt glyph atlas differs from the native primitive')
    for index,record in enumerate(table['klingon']['sampling']):
        case=find(13,index)
        ys=[case['b']-1-sum(bool(case['bits'][y*case['stride']+bit//8]&(0x80>>(bit%8)))<<bit for bit in range(6))for y in range(35)]
        if ys!=record['y']:raise ValueError('Independent native row barcode differs from the sampler')
    logo=Image.open(ART/'2600.png').convert('L');tile=Image.open(ART/'2630.png').convert('L')
    for case,expected in [(find(5,0),logo),(find(5,1),ImageOps.invert(logo)),(find(12,21),tile)]:
        if different(mono(case,expected.width),expected):raise ValueError('Native mono resource/NOTSRCCOPY identity differs')
    native=Image.open(reference/CAPTURE).convert('RGB');gold=Image.new('L',native.size)
    gold.putdata([255 if value==(255,191,16)else 0 for value in native.get_flattened_data()]);composed=compose_gold()
    if different(composed,gold):raise ValueError('Klingon gold-body compositor differs from the original scene')
    return dict(schemaVersion=1,module='communications',sourceHashes=table['sourceHashes'],
        nativeProbe=str(PROBE),nativeProbeSHA256=hashlib.sha256(raw).hexdigest(),nativeCaps=list(caps),
        nativeProgram='tools/reference_comms_gdi.c',nativeProgramSHA256=hashlib.sha256((ROOT/'tools/reference_comms_gdi.c').read_bytes()).hexdigest(),
        nativeExecutableSHA256=hashlib.sha256((reference/'driver-media/comms-gdi-probe/commsart.exe').read_bytes()).hexdigest(),
        toolchainArchiveSHA256=json.loads((reference/'toolchains/openwatcom-2026-11-01/SOURCE.json').read_text())['sha256'],
        samplerSHA256=hashlib.sha256(TABLE.read_bytes()).hexdigest(),atlasSize=list(atlas.size),atlasPixels=atlas.width*atlas.height,
        atlasSHA256=hashlib.sha256(atlas.tobytes()).hexdigest(),atlasDifferentPixels=0,independentCoordinateCases=10,
        logoPrimitivePixels=logo.width*logo.height*2,logoPrimitiveDifferentPixels=0,noKillPrimitivePixels=tile.width*tile.height,noKillPrimitiveDifferentPixels=0,
        capture=str(CAPTURE),captureSHA256=hashlib.sha256((reference/CAPTURE).read_bytes()).hexdigest(),
        poseSHA256=hashlib.sha256(POSE.read_bytes()).hexdigest(),goldMaskSHA256=hashlib.sha256(composed.tobytes()).hexdigest(),
        goldPixels=sum(value!=0 for value in composed.get_flattened_data()),goldDifferentPixels=0,
        scope='Finite native1-bitPICT row sampling and10-glyph atlas; original mono logo/NOT andNO KILL primitive identities; one native gold glyph-body mask. Whole logo/DC state, complete rare saver scene, native random/clock/audio alignment are not qualified.')


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('reference',type=Path);args=parser.parse_args()
    print(json.dumps(qualify(args.reference),indent=2))
