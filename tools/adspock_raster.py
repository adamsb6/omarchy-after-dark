"""Build separate original Spock device-index artwork and monochrome masks.

Palette matching comes from the repeated native fullscreen profile, keeping
physical device RGB and original IndexToColor's canonical RGB16 separate.
No original code executes during import. Cached resizing is attached only when
its independent native sampler is available; raw planes never lose hidden RGB.
"""
import hashlib
import json
from pathlib import Path
from adextract import extract

PROFILE=Path(__file__).parent/'data/spock-device-palette.json'
HASHES={'SPOCK.AD':'080ac3c72daeba2f9e85c38cdf2134e8b1e486688f2df3157ef8dc82cdce469f',
        'ST_SVGA.DLL':'7af2aa7584e585d2095b4ef7f197f200fbea109138fb0341506d5f975546b9b9',
        'ST_MASKS.DLL':'eec4950cdcdd8b53d1ea9ee65963dedb333bcc4a35d8b2ceab204f2873341f82'}


def nearest_index(rgb,palette):
    index=min(range(len(palette)),key=lambda i:sum((palette[i][j]-rgb[j])**2 for j in range(3)))
    return 0 if index==0 else 255 if index==245 else index+9


def spock_raster_data(source):
    from adstartrek import bitmap_data
    source=Path(source)
    for name,digest in HASHES.items():
        if hashlib.sha256((source/name).read_bytes()).hexdigest()!=digest:raise ValueError('Unqualified Spock raster '+name)
    native=json.loads(PROFILE.read_text());palette=native['mapPalette'];cache={}
    def index(rgb):
        if rgb not in cache:cache[rgb]=nearest_index(rgb,palette)
        return cache[rgb]
    _,resources=extract(source/'SPOCK.AD');local=bitmap_data(resources)
    _,resources=extract(source/'ST_SVGA.DLL');shared=bitmap_data(resources)
    _,resources=extract(source/'ST_MASKS.DLL');masks=bitmap_data(resources)
    frames={}
    ids=[rid for rid in local if 3200<=rid<=3302 or rid in [1640,1641,1642,3310]]+[3006,1640,1641,1642]
    for rid in sorted(ids):
        variants=local.get(rid,shared.get(rid));resource,image,depth=max(variants,key=lambda row:(row[2],row[0].type));image=image.convert('RGB');w,h=image.size
        mono=[row for row in variants if row[2]==1]
        mask=(max(mono,key=lambda row:row[0].type)[1]if mono else masks[rid][0][1]).convert('L')
        if mask.width<w or mask.height<h:raise ValueError('Spock source mask does not cover its color rectangle')
        pixels=list(image.get_flattened_data());binary=[bool(value)for value in mask.get_flattened_data()]
        packed=bytearray((mask.width*mask.height+7)//8)
        for p,bit in enumerate(binary):
            if bit:packed[p>>3]|=128>>(p&7)
        frames[str(rid)]=dict(w=w,h=h,indices=bytes(index(rgb)for rgb in pixels).hex(),mask=packed.hex(),
            resourceType=resource.type,sourceDepth=depth,maskWidth=mask.width,maskHeight=mask.height,
            hiddenColorPixels=sum(bool(mask.getpixel((x,y)))and image.getpixel((x,y))!=(0,0,0)for y in range(h)for x in range(w)))
    profile={key:native[key]for key in ['profileId','devicePalette','displayPalette','canonical','mapPalette','sourceColorMap','nearest','scope']}
    profile['nativeProfileSha256']=hashlib.sha256(PROFILE.read_bytes()).hexdigest()
    cached_path=Path(__file__).parent/'data/spock-nomad-native-bank.json'
    cached=json.loads(cached_path.read_text())
    if cached['profileId']!=native['profileId']:raise ValueError('Native cached Spock artwork uses another device palette')
    physical_hash=hashlib.sha256(bytes(value for rgb in native['devicePalette']for value in rgb)).hexdigest()
    if cached['proof']['devicePaletteRgbBytesSha256']!=physical_hash or cached['proof']['profileFileSha256']!=hashlib.sha256(PROFILE.read_bytes()).hexdigest():
        raise ValueError('Native cached Spock artwork profile no longer matches its measured palette')
    for record in cached['proof']['sources']:
        if HASHES.get(record['name'])!=record['sha256']:raise ValueError('Unqualified native cached Spock source '+record['name'])
    packed=bytes.fromhex(cached['maskBitsHex']);width=cached['width'];height=cached['height'];stride=cached['maskStride'];mask=bytearray((width*height+7)//8)
    for y in range(height):
        for x in range(width):
            if packed[y*stride+(x>>3)]&(128>>(x&7)):
                bit=y*width+x;mask[bit>>3]|=128>>(bit&7)
    cached_frames={'3006':dict(w=width,h=height,indices=cached['colorIndicesHex'],mask=mask.hex(),maskWidth=width,maskHeight=height,
        source='Qualified native cached Nomad body; static art captured before flight and lamps',
        artifactSha256=hashlib.sha256(cached_path.read_bytes()).hexdigest(),proof=cached['proof'])}
    samplers=json.loads((Path(__file__).parent/'data/spock-padded-cache-sampling.json').read_text())
    unequal=json.loads((Path(__file__).parent/'data/spock-unequal-mask-sampling.json').read_text())
    cache_sampling={str(1640+i):frame for i,frame in enumerate(samplers['horta']['frames'])}
    for rid,frame in unequal['frames'].items():
        original=frames[rid];w=frame['width'];h=frame['height']
        if [original['w'],original['h']]!=[w,h]:raise ValueError('Spock mask upload target disagrees with original color bounds')
        cache_sampling[rid]=dict(width=w,height=h,color=dict(x=list(range(w)),y=list(range(h))),mask=dict(x=frame['x'],y=frame['y']))
    return dict(ready=True,sourceHashes=HASHES,profile=profile,frames=frames,cachedFrames=cached_frames,cacheSampling=cache_sampling,
        samplers=samplers,unequalMaskProvenance=unequal['provenance'],
        source='Original separate color/mask resources; independent full planes and native Canvas.ColorToIndex matching',
        limits=['Raw native bank caching/driver realization must be compared independently from palette matching',
                'Initial cache uploads stretch full monochrome bounds to color-frame bounds; unequal mask dimensions require their own qualified upload sampling',
                'Resampled Flower/Horta/Nomad paths require separate native axis maps; do not alpha-resize these frames'])
