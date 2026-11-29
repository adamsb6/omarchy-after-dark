#!/usr/bin/env python3
"""Recover Mission/Spock composition tables from the supplied 1992 NE binaries.

Reads code/data and relocation records; never loads or executes original code.
Offsets are hash-pinned. Actor coordinates and drawing order are literal tables,
not estimates from a recording or assumptions based on adjacent bitmap IDs.
"""
import argparse
import hashlib
import json
from pathlib import Path
import re
import struct

SOURCE_HASHES = {
    'MISSION.AD': '12cdbcc9f6142095be64f4859a1c4d6eb969464e4540be49e2609c17b6622e04',
    'SPOCK.AD': '080ac3c72daeba2f9e85c38cdf2134e8b1e486688f2df3157ef8dc82cdce469f',
}


def segments(path):
    data = path.read_bytes()
    if hashlib.sha256(data).hexdigest() != SOURCE_HASHES[path.name]:
        raise ValueError('Actor tables are qualified only for the supplied 1992 ' + path.name)
    word = lambda p: struct.unpack_from('<H', data, p)[0]
    ne = struct.unpack_from('<I', data, 0x3c)[0]
    if data[ne:ne + 2] != b'NE': raise ValueError('Expected NE binary')
    result = []
    for i in range(word(ne + 0x1c)):
        off, size, flags, _ = struct.unpack_from('<4H', data, ne + word(ne + 0x22) + 8*i)
        off <<= word(ne + 0x32); size = size or 65536
        chunk = data[off:off + size]; relocs = {}
        if flags & 0x100:
            for j in range(word(off + size)):
                _, kind, address, a, b = struct.unpack_from('<BB3H', data, off + size + 2 + 8*j)
                seen = set()
                while address != 65535:
                    if address in seen or address + 2 > size: raise ValueError('Invalid relocation chain')
                    seen.add(address); relocs[address] = (kind & 3, a, b)
                    if kind & 4: break
                    address = struct.unpack_from('<H', chunk, address)[0]
        result.append((chunk, relocs))
    return result


def words(data, offset=0, count=None):
    if count is None: count = (len(data)-offset)//2
    return list(struct.unpack_from('<' + 'h'*count, data, offset))


def pairs(data):
    return [data[i:i+2] for i in range(0, len(data), 2)]


def ne_resource(path, kind, rid):
    """Read one integer-named resource from the already hash-qualified NE."""
    data=path.read_bytes();word=lambda p:struct.unpack_from('<H',data,p)[0]
    ne=struct.unpack_from('<I',data,0x3c)[0];table=ne+word(ne+0x24)
    shift=word(table);at=table+2
    while at+8<=len(data) and word(at):
        resource_type,count=word(at),word(at+2);at+=8
        for _ in range(count):
            offset,length,_,name,_,_=struct.unpack_from('<6H',data,at);at+=12
            if resource_type&32767==kind and name&32767==rid:
                return data[offset<<shift:(offset+length)<<shift]
    raise ValueError('Missing qualified NE resource '+str((kind,rid)))


def mission_data(path):
    source = segments(path); code, relocs = source[16]; ds = source[129][0]
    # 17:0000..06c9 is a static initializer: only ES:[literal] writes.
    # Its 36 ten-byte records in segment64 contain color, count and POINT farptr.
    initialized = {}
    for match in re.finditer(rb'\x26\xc7\x06(..)(..)', code[:0x6ca], re.S):
        address, value = struct.unpack('<HH', match[1] + match[2])
        target = relocs.get(match.start()+5)
        initialized[address] = target[1] if target and target[0] == 0 else value
    banks = []
    for bank in range(3):
        polygons = []
        for i in range(12):
            off = 6 + (bank*12+i)*10
            color = words(ds, initialized[off], 3)
            count = initialized[off+4]
            point_segment = initialized[off+8]
            points = pairs(words(source[point_segment-1][0], initialized[off+6], count*2))
            polygons.append(dict(rgb=[(n & 65535)>>8 for n in color], points=points))
        banks.append(polygons)
    tube_code,tube_relocs=source[45];tube_polygons=[]
    for offset,target in sorted(tube_relocs.items()):
        if target[0]!=0 or not 108<=target[1]<=128: continue
        stores=list(re.finditer(rb'\x26\xc7\x87(..)(..)',tube_code[offset-60:offset+2],re.S))
        if len(stores)<3: raise ValueError('Scotty polygon initializer no longer matches')
        color_offset=struct.unpack('<H',stores[-3][2])[0]
        count=struct.unpack('<H',stores[-2][2])[0]
        color=words(ds,color_offset,3)
        points=pairs(words(source[target[1]-1][0],0,count*2))
        tube_polygons.append(dict(rgb=[(n&65535)>>8 for n in color],points=points))
    if len(tube_polygons)!=81: raise ValueError('Expected63 background and18 electrical Scotty polygons')
    palette=ne_resource(path,32515,132)
    count=struct.unpack_from('<H',palette,2)[0]
    # OriginalXPalette.Load (AD_MOD23:04a1) omits black/white records. They
    # remain reserved display colors; the resulting Tube palette has77 entries.
    palette_colors=[list(palette[4+4*i:8+4*i]) for i in range(count)]
    palette_colors=[color[:3] for color in palette_colors if color not in [[0,0,0,0],[255,255,255,0]]]
    electrical=[]
    for bank,(on,off) in enumerate([(0x3ca,0x3d6),(0x412,0x406),(0x52a,0x3ee)]):
        colour=lambda offset:[(n&65535)>>8 for n in words(ds,offset,3)]
        electrical.append(dict(
            lamps=[dict(rect=words(source[106][0],0x36a,4),onRGB=colour(0x3d0),offRGB=colour(0x3dc),initialOn=True),
                dict(rect=words(source[106][0],0x372,4),onRGB=colour(on),offRGB=colour(off),initialOn=False)],
            surfaces=[dict(rect=words(source[106][0],0x38a,4),on=tube_polygons[63+2*bank:65+2*bank],off=tube_polygons[72+2*bank:74+2*bank]),
                dict(rect=words(source[106][0],0x392,4),on=[tube_polygons[69+bank]],off=[tube_polygons[78+bank]])]))
    return dict(sourceSha256=SOURCE_HASHES[path.name], origin='screen-center',
        polygonSource='MISSION 17:0000-06c9 / 17:090e-0948; data64,74-85',
        polygonDepths=[8,4,1], polygons=banks,
        bridgeDisplays=[dict(bitmap=3480+i, xy=xy) for i,xy in enumerate(pairs(words(source[62][0]))[:2])],
        enterpriseDisplay=dict(bitmap=3490, positions=pairs(words(source[65][0])), frames=words(source[66][0],0,2), default=1),
        kirk=dict(torso=dict(bitmap=3430, positions=pairs(words(source[85][0])), frames=words(source[86][0],4,2)),
            # The first words are the image *loading* order. GetImage reads
            # a second table: fifteen logical head poses reuse nine images.
            head=dict(bitmap=3450, positions=pairs(words(source[87][0],0,30)), frames=words(source[88][0],0x12,15)),
            mouth=dict(bitmap=3550, positions=pairs(words(source[87][0],0x3c,20)), frames=words(source[89][0],0x0c,10)),
            eyes=dict(bitmap=3520, positions=pairs(words(source[87][0],0x64,20)), frames=words(source[90][0],0x0c,10)),
            arm=dict(bitmap=3400, positions=pairs(words(source[59][0])), frames=words(source[60][0],0,10)),
            legs=dict(bitmap=3560, xy=words(source[70][0],0,2)),
            poseSource='MISSION 21:0000/089a; head19:025d/034b/0469, overlays19:0512/05ab/062c/06c5; data88-91',
            headReadyMaximum=9, mouthRequiresSound=True,
            # Each row is global pose1..21 -> logical head/torso/arm. The
            # source switch calls the three subclass Select functions; these
            # are not adjacent bitmap IDs or a guessed animation sequence.
            poseComponents=[[2,0,0],[1,0,0],[0,0,0],[3,0,0],[4,0,0],[5,0,0],
                [9,1,6],[9,1,7],[9,1,9],[7,1,3],[6,1,3],[8,1,3],[9,1,3],
                [9,1,8],[9,1,4],[9,1,5],[10,0,0],[11,1,1],[12,1,2],[13,1,3],[14,1,1]],
            poseMilliseconds=100,holdRandomMilliseconds=2000,mouthMilliseconds=100,blinkMilliseconds=200,
            background=dict(source='MISSION17:0826/1324/140a/169e/1a8e/1b8e/21e6/2797/2a42/2b51/30db;15:1107-139f',
                opaqueBitmaps=[3480,3481,3490,3491,3500,3501,3502,3503,3571],
                console=dict(columns=6,rows=7,pitch=[7,4],size=[43,29],gridRGB=[31,31,31]),
                meter=dict(bitmap=3571,xy=[57,-55]),star=dict(bitmap=3503,xy=[38,-189]),
                lamps=[dict(rect=words(source[61][0],4,4),onRGB=[255,153,0],offRGB=[127,0,0]),
                    dict(rect=words(source[61][0],12,4),onRGB=[191,191,0],offRGB=[95,159,0])],
                tribbles=dict(bitmaps=list(range(1200,1205)),positions=pairs(words(source[69][0])),scaleDivisor=2,
                    sounds=[struct.unpack_from('<H',ds,0x12c)[0]+struct.unpack_from('<H',ds,0x12e+i*2)[0]for i in range(2)],
                    squeezeDivisors=[16,8],source='17:27c6 static half-size;2a42/2b51 alternating compressed sprite')),
            embeddedNomad=dict(chanceDivisor=25,bottomInset=110,
                arrivalMilliseconds=[3000,5000],quoteDelayMilliseconds=[3000,3000],quoteTailMilliseconds=200,
                quote=1912,scratchImageSize=[300,170],rareScratchImageSize=[300,220],
                source='MISSION15:0490-0501/060a-0671/0c06-0cfe/139f-1541;17:094a-0a34/1a8e; independent of shared26 forced-return quote')),
        consolePositions=pairs(words(source[67][0])),
        bridgeSounds=dict(cues=[sum(struct.unpack_from('<HH',ds,0x432+slot*4)) for slot in words(source[92][0],0x18,8)],
            source='MISSION 22:080a-0846 load table93:0018 -> DS:0432; 22:304d-3182 timer/busy/Play',
            initialMilliseconds=[3000,24000],pauseMilliseconds=[1500,12000],burstAdvance=[1,4]),
        tube=dict(polygonDepths=[4,8,1],polygons=[tube_polygons[i:i+21] for i in range(0,63,21)],
            source='MISSION 46:0211-11dc initializer, 46:1810-18f0 depth bank; data107-127',
            controller=dict(source='MISSION45:063a-1049; vtable45:11e2; commonDone26:0507',
                headStepMilliseconds=35,armStepMilliseconds=200,headHoldRandomMilliseconds=2500,
                armHoldRandomMilliseconds=2500,flashHoldRandomMilliseconds=10000,
                flashStepMilliseconds=200,paletteStepMilliseconds=20),
            backplateEllipse=dict(rect=words(source[106][0],0x37a,4),
                depthColors=[[(n&65535)>>8 for n in words(ds,offset,3)] for offset in [0x52a,0x3e2,0x40c]],
                source='MISSION46:1e80-1feb FillEllipse; data107:037a, DS130:052a/03e2/040c'),
            electrical=dict(banks=electrical,source='MISSION46:172a initialization,014b rectangles,220c polygon patches;1de1/22b9 toggle original slots'),
            palette=dict(resource=132,colors=palette_colors,swapRGB=colour(0x412),alternateRGB=colour(0x3e8),
                source='MISSION45:0174-01c5 loadsPAL132 for8bit;45:10cc copies CURRENT palette,queries nearest thenwrites literal colors;AD_MOD23:036a uses L1 distance,first tie'),
            torso=dict(bitmap=3330,xy=words(source[100][0],0,2)),
            sleeve=dict(bitmap=3340,positions=pairs(words(source[98][0])),frames=words(source[99][0],0,2)),
            arm=dict(bitmap=3350,positions=pairs(words(source[102][0])),frames=words(source[103][0],4,4)),
            head=dict(bitmap=3360,positions=pairs(words(source[104][0])),frames=words(source[105][0],0,5))),
        placementSource='MISSION 16:0097/0136,18:0097/0117,19:025d; data60,61,63,66,68,71,86-89')


def spock_data(path):
    source = segments(path); ds = source[14][0]
    def table(group, frame, xy, parts, frames, reference):
        n = parts*frames
        return dict(parts=parts, frames=frames, groups=words(ds,group,n), images=words(ds,frame,n),
            centers=pairs(words(ds,xy,n*2)), source=reference)
    return dict(sourceSha256=SOURCE_HASHES[path.name], origin='head-center',
        banks=[3200,3200,3215,3220,3230,3245,3270,3300], mirroredBanks=[1],
        placementSource='SPOCK 5:232b-2497 centers each ZeroBaseXRect; 4:012e ascending slots',
        pose=table(0x236,0x244,0x252,7,1,'SPOCK 5:2815; data15:0236/0244/0252'),
        heads=table(0x26e,0x280,0x292,1,9,'SPOCK 5:2815; data15:026e/0280/0292'),
        mirroredHeadOrder=words(ds,0x2b6,9),
        walkIntro=[words(ds,0xdd2+i*40,20)for i in range(4)],
        bending=table(0x1d6,0x1ee,0x206,4,3,'SPOCK 5:26ad; data15:01d6/01ee/0206')|dict(independentColumns=True),
        sequences={
            'scan':table(0x2d8,0x33a,0x39c,7,7,'SPOCK 7:0051'),
            'communicator':table(0x460,0x4a6,0x4ec,7,5,'SPOCK 7:0a79'),
            'mind-meld':table(0x578,0x5be,0x604,7,5,'SPOCK 7:0fa6'),
            'lyre':table(0x690,0x6a8,0x6c0,6,2,'SPOCK 7:19f5'),
            'drop-tricorder':table(0x76a,0x804,0x89e,7,11,'SPOCK 7:254d'),
            'walk':table(0xa12,0xb02,0xbf2,8,15,'SPOCK 8:01b9'),
            'phaser':table(0xe92,0xef4,0xf56,7,7,'SPOCK 8:171e'),
        },
        lyreHandCenters=pairs(words(ds,0x6f0,14)), lyreHandFrames=words(ds,0x70c,7),
        lyreCadenceMilliseconds=words(source[6][0],0x2007,1)[0],
        lyreChoreographySource='SPOCK 7:2001-24ef; 9 pickup175ms steps, phrase state, 9 reverse/setdown steps',
        lyrePhrases=[words(ds,0x71a+i*16,8) for i in range(5)],
        lyreSounds=dict(cues=[1506,1507,1508], milliseconds=[3010,1580,940],
            source='SPOCK 7:1bae-1c67 loads voices; 7:21bf-2289 reads phrase row*16 and plays slot; 100+rand()%150 pause'),
        dropTricorderFrames=words(ds,0x9d2,24), dropSetdown=words(ds,0xa02,7),
        phaserAimRows=[words(ds,0x101a+i*14,7) for i in range(4)],
        sequenceSounds=dict(phaser=dict(cue=1902,source='SPOCK 8:193d-1970 load; 8:2146 controller Play'),
            dropTricorder=dict(cue=1909,source='SPOCK 7:26e6 load; 7:2c6c Play')),
        sentinels=dict(unchanged=-1,hidden=-2,unchangedCenter=[-100,-100]))


def actor_data(path):
    return mission_data(path) if path.name == 'MISSION.AD' else spock_data(path) if path.name == 'SPOCK.AD' else None


if __name__ == '__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('source',type=Path);parser.add_argument('--output',type=Path,default=Path(__file__).resolve().parents[1]/'all/art/startrek')
    args=parser.parse_args()
    for name, slug in [('MISSION.AD','mission'),('SPOCK.AD','spock')]:
        manifest=args.output/slug/'index.json'; data=json.loads(manifest.read_text())
        data['actorData']=actor_data(args.source/name)
        manifest.write_text(json.dumps(data,indent=2,ensure_ascii=False)+'\n')
