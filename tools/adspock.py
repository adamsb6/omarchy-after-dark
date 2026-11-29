"""Read hash-qualified original Spock motion data; never execute original code."""
import hashlib
import json
from pathlib import Path
import struct
from ne16 import NE
from admission import sound_lengths
from adspock_raster import spock_raster_data

HASHES = {'SPOCK.AD': '080ac3c72daeba2f9e85c38cdf2134e8b1e486688f2df3157ef8dc82cdce469f',
          'AD_MOD.DLL': 'dbed8f20d028f94420dba25b34fea97785901f5517911f2a70a8639a0b3f3306'}


def spock_source_data(source):
    source = Path(source)
    for name, digest in HASHES.items():
        if hashlib.sha256((source/name).read_bytes()).hexdigest() != digest:
            raise ValueError('Unqualified original ' + name)
    shared = NE(source/'AD_MOD.DLL')
    data = NE(source/'SPOCK.AD').segs[14]['data']
    sounds=sound_lengths(source/'ST_SND.DLL')
    graphics=json.loads((Path(__file__).parent/'data/spock-graphics-layout.json').read_text())
    graphics['native']=json.loads((Path(__file__).parent/'data/spock-native-bank-layout.json').read_text())
    return dict(sourceHashes=HASHES, raster=spock_raster_data(source), graphics=graphics,soundMilliseconds=sounds['milliseconds'],
        soundSourceSha256=sounds['sourceSha256'], path=dict(
        source='SPOCK4:29d9 Initialize / 2ac2 GetPoint; AD_MOD43:00a6 FSINI, data63:030a',
        sineHalf=list(struct.unpack_from('<129H', shared.segs[62]['data'], 0x30a)),
        spacing=10, amplitude=75), horta=dict(source='SPOCK4:038b/0a8b;3:0372 InsetXRect(-25,-12) expands each original frame',frames=[dict(id=1640,w=50,h=24),dict(id=1641,w=46,h=24),dict(id=1642,w=48,h=24)],bankInsets=[-25,-12],bankFrames=[dict(w=100,h=48),dict(w=96,h=48),dict(w=98,h=48)]),
        greeting=dict(source='SPOCK8:0e05/0f18/1121; data15:0e72/0e7a/0e8a',action=0,constructor='8:0e05',update='8:0f18',cue=1001,
            armFrames=list(struct.unpack_from('<4h',data,0xe72)),armCenters=[list(struct.unpack_from('<2h',data,0xe7a+i*4))for i in range(4)],milliseconds=list(struct.unpack_from('<4h',data,0xe8a))),
        salute=dict(source='SPOCK8:12a1/13e6',action=1,constructor='8:12a1',update='8:13e6',cue=1503),
        nomad=dict(source='SPOCK7:2f44/32f5; SPOCK4:323e/3276/3343/344c',action=12,constructor='7:2f44',update='7:32f5',cue=1912,
            pathSpacing=5,pathAmplitude=75,pathWaves=1,composition=dict(source='SPOCK4:2e74–2f14;5:01ca padding flag;3:0166/0372',bitmap=3006,insetDivisor=4,dimensions=[26,104],unalignedDimensions=[28,104],maximum=[56,208],canvas=[32,104],lowColorBitmap=3310,
                lowColorDimensions=[27,115],sampling=json.loads((Path(__file__).parent/'data/spock-nomad-sampling.json').read_text())),
            lampSizes=[list(struct.unpack_from('<2H',data,0x176+i*4))for i in range(5)],lampPositions=[list(struct.unpack_from('<2h',data,0x18a+i*4))for i in range(5)],
            lampColors=[list(struct.unpack_from('<3H',data,0x19e+i*6))for i in range(4)],white=list(struct.unpack_from('<3H',data,0x1074)),black=list(struct.unpack_from('<3H',data,0x107a))),
        phaser=dict(source='SPOCK8:16cd/1a13/2146/2311;data15:1052/106a',
            polygons=[[list(struct.unpack_from('<2h',data,0x1052+i*12+j*4))for j in range(3)]for i in range(2)],
            centers=[list(struct.unpack_from('<2h',data,0x106a+i*4))for i in range(2)],
            white=list(struct.unpack_from('<3H',data,0x1074)),black=list(struct.unpack_from('<3H',data,0x107a)),lineColor=list(struct.unpack_from('<3H',data,0x1086))),
        flower=dict(source='SPOCK4:140a/1801/19fd',bitmap=3302,dimensions=[44,60],centerOffset=[64,70]),
        poof=dict(source='SPOCK4:1a16/21a5/22db/248b/275f/281f;5:29d2',
            centers=[list(struct.unpack_from('<2h',data,0xac+i*4))for i in range(15)],sizes=[list(struct.unpack_from('<2h',data,0xe8+i*4))for i in range(15)],
            symbolTypes=[list(struct.unpack_from('<8h',data,0x124+i*16))for i in range(3)],symbolPositions=[list(struct.unpack_from('<2h',data,0x154+i*4))for i in range(3)],
            initialRect=list(struct.unpack_from('<4h',data,0x160)),hiddenRect=list(struct.unpack_from('<4h',data,0x16e)),color=list(struct.unpack_from('<3H',data,0x168)),
            imageRect=[0,0,40,40],symbolBounds=[0,0,80,70],dissolveChunk=100,
            symbols=json.loads((Path(__file__).parent/'data/spock-poof-symbols.json').read_text())))
