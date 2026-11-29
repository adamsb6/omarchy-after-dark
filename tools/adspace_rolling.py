"""Literal SPACE20 steering tables and its twenty unscaled local SICT frames."""
import hashlib
from pathlib import Path
import struct
from PIL import ImageOps
from adextract import extract
from ne16 import NE


def attach_space_rolling(source, manifest):
    from adspace_ships import HASHES
    from adstartrek import bitmap_data
    source=Path(source)
    for name in ['SPACE.AD','AD_MOD.DLL']:
        if hashlib.sha256((source/name).read_bytes()).hexdigest()!=HASHES[name]:
            raise ValueError('Unqualified original '+name)
    module=NE(source/'SPACE.AD');shared=NE(source/'AD_MOD.DLL')
    _,resources=extract(source/'SPACE.AD');images=bitmap_data(resources)
    anchors=struct.unpack_from('<42h',module.segs[29]['data'],0x228)
    frames=[]
    for rid in range(2000,2020):
        variants=images[rid]
        image_resource,image,depth=next(v for v in variants if v[0].type==32517)
        mask_resource,mask,_=next(v for v in variants if v[2]==1)
        if depth!=4 or image.size!=mask.size:raise ValueError('Unqualified Rolling artwork')
        rgba=image.convert('RGBA');rgba.putalpha(ImageOps.invert(mask.convert('L')))
        if any(rgb[:3]!=(0,0,0)and rgb[3]==0 for rgb in rgba.getdata()):
            raise ValueError('Rolling artwork requires indexed two-ROP composition')
        record=manifest['bitmaps'][str(rid)]
        if [record['w'],record['h']]!=list(image.size):raise ValueError('Rolling art dimensions changed')
        frames.append(dict(art=str(rid),size=list(image.size),
            imageSha256=hashlib.sha256(image_resource.data).hexdigest(),
            maskSha256=hashlib.sha256(mask_resource.data).hexdigest(),
            rgbaSha256=hashlib.sha256(rgba.tobytes()).hexdigest()))
    manifest['spaceSource']['ships']['rolling']=dict(
        angles=list(struct.unpack_from('<20h',module.segs[29]['data'],0x1ae)),
        anchors=[list(pair)for pair in zip(anchors[::2],anchors[1::2])],
        asin=list(struct.unpack_from('<65i',shared.segs[62]['data'],0x40c)),frames=frames,
        source='SPACE20:028a/0328/05cd/06dc/0b20/0d0e/0d3d/0e5e, SPACE9:013a steering, SPACE14 signed-low-word RNG; AD_MOD43 fixed sqrt/divide/asin.',
        scope='Original local SICT/MICT pixels, no scaling. Zero nonblack RGB under white masks in all20 frames makes binary alpha equivalent for these banks. Callback uses original inclusive50ms gate; source state/RNG is separate from native wall-clock identity.')
