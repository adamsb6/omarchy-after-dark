"""Recover Tholian's indexed web textures and separate original mask planes."""
import hashlib
from pathlib import Path
import struct
from adextract import extract

THOLIAN_SHA256='68ec713409db4250092cce22e08d9afb2f4d71fc36044f5c1f33a8df116fa0f2'
SHARED_HASHES={
    'ST_SVGA.DLL':'7af2aa7584e585d2095b4ef7f197f200fbea109138fb0341506d5f975546b9b9',
    'ST_MASKS.DLL':'eec4950cdcdd8b53d1ea9ee65963dedb333bcc4a35d8b2ceab204f2873341f82'}


def tholian_data(source):
    from adstartrek import bitmap_data,resource_classes
    source=Path(source)
    if hashlib.sha256((source/'THOLIAN.AD').read_bytes()).hexdigest()!=THOLIAN_SHA256:
        raise ValueError('Tholian controller metadata requires the qualified original')
    for name,digest in SHARED_HASHES.items():
        if hashlib.sha256((source/name).read_bytes()).hexdigest()!=digest:
            raise ValueError('Unqualified Tholian artwork '+name)
    _,module=extract(source/'THOLIAN.AD')
    classes=resource_classes(module)
    raw=next(r.data for r in module if classes.get(r.type)=='PAL' and r.id==2)
    version,count=struct.unpack_from('<2H',raw)
    if version!=0x300 or count!=45:raise ValueError('Unexpected Tholian PALETTE')
    palette=[list(raw[4+i*4:7+i*4]) for i in range(count)]
    _,art=extract(source/'ST_SVGA.DLL')
    _,masks=extract(source/'ST_MASKS.DLL')
    art,masks=bitmap_data(art),bitmap_data(masks)
    textures={}
    for rid,size in [(2400,(81,3)),(2401,(59,59)),(2402,(90,5)),(2403,(67,67))]:
        resource,image,depth=next(row for row in art[rid] if row[2]==4)
        mask_resource,mask,mask_depth=next(row for row in masks[rid] if row[2]==1)
        if image.mode!='P' or image.size!=size or mask.size!=size:
            raise ValueError('Unexpected original web texture geometry')
        colours=image.getpalette()
        indices=[]
        for pixel in image.get_flattened_data():
            rgb=colours[pixel*3:pixel*3+3]
            if rgb not in palette:raise ValueError('Texture color absent from original scene palette')
            indices.append(palette.index(rgb))
        textures[str(rid)]=dict(w=size[0],h=size[1],pixels=bytes(indices).hex(),
            mask=''.join('1' if value else '0' for value in mask.get_flattened_data()),
            sourceSha256=hashlib.sha256(resource.data).hexdigest(),
            maskSha256=hashlib.sha256(mask_resource.data).hexdigest())
    return dict(sourceSha256=THOLIAN_SHA256,palette=palette,cyclingIndices=[23,24],textures=textures,
        source='THOLIAN2:0529 loads PALETTE/PAL2;2:05f8 chooses the two bright colors;6:0406 builds horizontal/diagonal banks with separate ST_MASKS masks. White mask bits preserve destination pixels.')


def attach_tholian_ships(source,out,manifest):
    """Apply recorded original5 canvas draws/flips before its final crop."""
    import json
    from PIL import Image,ImageOps
    from adstartrek import bitmap_data
    source,out=Path(source),Path(out)
    for name,digest in SHARED_HASHES.items():
        if hashlib.sha256((source/name).read_bytes()).hexdigest()!=digest:
            raise ValueError('Unqualified Tholian ship artwork '+name)
    _,colours=extract(source/'ST_SVGA.DLL');_,masks=extract(source/'ST_MASKS.DLL')
    colours,masks=bitmap_data(colours),bitmap_data(masks)
    plan=json.loads(Path(__file__).with_name('data').joinpath('tholian-ship-art.json').read_text())
    banks=[{},{}]
    for profile in plan['profiles']:
        canvases={}
        for event in profile['events']:
            name,kind=event['canvas'],event['kind'];l,t,r,b=event['rect']
            if kind=='offscreen':
                if event['depth'] not in [1,8]:raise ValueError('Unexpected original ship canvas depth')
                canvases[name]=Image.new('RGBA',(r-l,b-t),(0,0,0,255))
            elif kind=='image':
                bank=masks if event['monochrome'] else colours
                raw=next(row[1]for row in bank[int(event['bitmap'])]if row[2]==(1 if event['monochrome']else 4)).convert('RGBA')
                canvases[name].paste(tholian_ship_resample(raw,(r-l,b-t),event['monochrome']),(l,t))
            elif kind=='flip':
                image=canvases[name].crop((l,t,r,b))
                if event['flip'][0]:image=ImageOps.mirror(image)
                if event['flip'][1]:image=ImageOps.flip(image)
                canvases[name].paste(image,(l,t))
            else:raise ValueError('Unqualified original ship raster command '+kind)
        sprite=profile['sprite'];image=canvases[sprite['image']].crop(sprite['imageRect'])
        mask=canvases[sprite['mask']].crop(sprite['maskRect']).convert('L')
        image.putalpha(ImageOps.invert(mask))
        file=f'tholian-ship-{profile["large"]}-{profile["mode"]}.png';image.save(out/file)
        key=f'tholian-ship-{profile["large"]}-{profile["mode"]}'
        banks[profile['large']][str(profile['mode'])]=dict(bitmap=key,w=image.width,h=image.height)
        manifest['bitmaps'][key]=dict(file=file,w=image.width,h=image.height,monochrome=False)
    manifest['webSource']['shipBanks']=banks


def tholian_ship_resample(image,size,monochrome=False):
    """Use independently measured native color/mask sampling for both small banks."""
    from PIL import Image
    image=image.convert('RGBA')
    import json
    banks=json.loads(Path(__file__).with_name('data').joinpath('tholian-ship-sampling.json').read_text())['banks']
    key=f'{image.width}x{image.height}:{size[0]}x{size[1]}'
    if key in banks:
        mapping=banks[key]['mask' if monochrome else 'color'];xx,yy=mapping['x'],mapping['y']
    elif image.size==tuple(size):return image.copy()
    else:raise ValueError('Unqualified native Tholian raster size '+key)
    result=Image.new('RGBA',size);result.putdata([image.getpixel((x,y))for y in yy for x in xx]);return result
