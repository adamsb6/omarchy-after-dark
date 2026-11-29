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
        if target[0]!=0 or not 108<=target[1]<=127 or len(tube_polygons)>=63: continue
        stores=list(re.finditer(rb'\x26\xc7\x87(..)(..)',tube_code[offset-60:offset+2],re.S))
        if len(stores)<3: raise ValueError('Scotty polygon initializer no longer matches')
        color_offset=struct.unpack('<H',stores[-3][2])[0]
        count=struct.unpack('<H',stores[-2][2])[0]
        color=words(ds,color_offset,3)
        points=pairs(words(source[target[1]-1][0],0,count*2))
        tube_polygons.append(dict(rgb=[(n&65535)>>8 for n in color],points=points))
    if len(tube_polygons)!=63: raise ValueError('Expected three 21-polygon Scotty banks')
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
            embeddedNomad=dict(chanceDivisor=25,bottomInset=110,source='MISSION15:0490-04b8/060a-0671; independent of shared26 forced-return quote')),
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
        dropTricorderFrames=words(ds,0x9d2,24),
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
