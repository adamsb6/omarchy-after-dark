"""Lossless source-art variants for Kirk's original opaque blits and stretch."""
from PIL import Image


def attach_kirk_art(out, manifest, stretch):
    data=manifest['actorData']['kirk']['background']
    data['opaque']={}
    for rid in data['opaqueBitmaps']:
        original=manifest['bitmaps'][str(rid)]
        # PNG retains the original RGB under zero alpha; browser canvas does
        #not. CopyPixels did not load/use these masks, so preserve every RGB.
        with Image.open(out/original['file']) as image:
            opaque=image.convert('RGB').convert('RGBA')
        key=f'mission-kirk-opaque-{rid}';name=key+'.png';opaque.save(out/name)
        manifest['bitmaps'][key]=dict(file=name,w=opaque.width,h=opaque.height,monochrome=False)
        data['opaque'][str(rid)]=key
    tribbles=data['tribbles'];tribbles['banks']={}
    for rid in tribbles['bitmaps']:
        original=manifest['bitmaps'][str(rid)];width,height=original['w']//2,original['h']//2
        sizes=[(width,height),(width-2*(width//16),height-height//8)]
        keys=[]
        with Image.open(out/original['file']) as image:
            for size in sizes:
                key=f'mission-kirk-tribble-{rid}-{size[0]}x{size[1]}';name=key+'.png'
                stretch(image,size).save(out/name)
                manifest['bitmaps'][key]=dict(file=name,w=size[0],h=size[1],monochrome=False)
                keys.append(key)
        tribbles['banks'][str(rid)]=keys
