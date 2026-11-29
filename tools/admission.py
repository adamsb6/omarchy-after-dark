#!/usr/bin/env python3
"""Recover The Mission's viewscreen framing and episode factory from the 1992 source.

Reads the hash-qualified NE binary. No original instructions or Windows APIs run.
This standalone exporter intentionally does not change the active port manifest.
"""
import argparse
import hashlib
import io
import json
from pathlib import Path
import struct
import wave

from adstartrek_actors import SOURCE_HASHES, segments, words, pairs


def sound_lengths(path):
    """Original XSound.GetSoundLength truncates PCM frames*1000/rate."""
    from adextract import extract
    expected='127044f4e7c86ed7b6a024061f80bbd7b153235ded34465ba6b46b095908cd17'
    if hashlib.sha256(path.read_bytes()).hexdigest()!=expected:
        raise ValueError('Mission audio timing is qualified only for the original1992 ST_SND.DLL')
    result={}
    for cue in extract(path)[1]:
        with wave.open(io.BytesIO(cue.data)) as stream:
            result[str(cue.id)]=stream.getnframes()*1000//stream.getframerate()
    return dict(sourceSha256=expected,milliseconds=result,
        source='AD_MOD13:0320 sampleCount*1000/sampleRate, integer truncation')


def random_step(seed):
    seed=(seed*0x15a4e35+1)&0xffffffff
    return seed,(seed>>16)&32767


def random_range(seed,bound):
    """27:0014 uses the original draw as the HIGH word of unsigned modulo."""
    if bound<=0:return seed,0
    seed,draw=random_step(seed)
    return seed,(draw<<16)%bound


def camera_choice(seed,previous,forced_return=False):
    """Original22:1361-13d5; camera identifiers0/2/3 are source state values."""
    if previous not in [0,2,3]:raise ValueError('Unknown source camera identifier')
    if forced_return:return seed,0
    while True:
        seed,draw=random_step(seed);choice=(draw*10)//32768
        camera=0 if choice<5 else 2 if choice<8 else 3
        if camera!=previous:return seed,camera


def bezier_weights(count=255):
    """Original4:0277-03a2 builds Q16 Bernstein weights using11:00fd.

    The inverse step is truncated first; reversing these rounded tables for
    the second half matters. Computing floating-point Bézier weights directly
    gives different integer pixels. Both endpoint slots are unused by4's loop.
    """
    if not 1<=count<=1024:raise ValueError('Bounded curve count must be1..1024')
    a=[0]*(count+1);b=a.copy();step=65536//count
    multiply=lambda x,y:(-1 if (x<0)!=(y<0) else 1)*(abs(x*y)//65536)
    for i in range(1,count):
        t=step*i;other=65536-t
        square=multiply(other,other)
        a[i]=multiply(square,other);b[i]=multiply(square,t)*3
    return dict(count=count,scale=65536,a=a,b=b)


def bezier_points(controls,count=255):
    """Original4:00f0-0269 /03ba-0578, plus the caller's final endpoint."""
    if len(controls)!=4 or any(len(point)!=2 for point in controls):
        raise ValueError('A cubic curve needs four2D control points')
    def integer(value):
        if not isinstance(value,int) or not -32768<=value<=32767:
            raise ValueError('Original control coordinates are signed16-bit integers')
        return ((value-(value<0)+32768)%65536)-32768
    points=[[integer(value) for value in point] for point in controls]
    weights=bezier_weights(count);a,b=weights['a'],weights['b']
    result=[points[0]]
    for i in range(1,count):
        point=[]
        for axis in [0,1]:
            value=sum(points[j][axis]*weight for j,weight in enumerate([a[i],b[i],b[count-i],a[count-i]]))
            value=(value+32768)&0xffffffff
            if value>=0x80000000:value-=0x100000000
            point.append(value>>16)
        result.append(point)
    #4 writes the first endpoint;40:0320-033c explicitly writes the last.
    result.append(list(controls[3]));return result


def rectangle_sequence(start,end,count):
    """Original37:0541 interpolation used by the encounter image banks.

    Each endpoint difference first wraps as a signed16-bit subtraction;
    intermediate division truncates toward zero. Endpoints are copied whole.
    This qualifies the bank rectangles, not Windows' eventual stretch pixels.
    """
    if not 2<=count<=64 or any(len(v)!=4 for v in [start,end]):
        raise ValueError('A bounded rectangle bank needs two rectangles and2..64 frames')
    if any(not isinstance(n,int) or not -32768<=n<=32767 for v in [start,end] for n in v):
        raise ValueError('Original rectangle coordinates are signed16-bit integers')
    wrap=lambda n:((n+32768)%65536)-32768
    result=[list(start)]
    for i in range(1,count-1):
        rect=[]
        for a,b in zip(start,end):
            product=wrap(b-a)*i
            step=(-1 if product<0 else 1)*(abs(product)//(count-1))
            rect.append(wrap(a+step))
        result.append(rect)
    result.append(list(end));return result


def linear_points(start,end,count):
    """27:012b writes count Q16 points; callers copy the endpoint separately."""
    if len(start)!=2 or len(end)!=2 or not 1<=count<=1024:
        raise ValueError('A bounded source line needs two points and1..1024 samples')
    wrap16=lambda n:((n+32768)%65536)-32768
    steps=[]
    for a,b in zip(start,end):
        value=wrap16(b-a)*65536;steps.append((-1 if value<0 else 1)*(abs(value)//count))
    result=[]
    for i in range(count):
        point=[]
        for n,step in zip(start,steps):
            value=(n*65536+i*step)&0xffffffff
            point.append((value-0x100000000 if value>=0x80000000 else value)>>16)
        result.append(point)
    return result


def attach_mission_banks(out,manifest,stretch):
    """Derive the literal37 image-bank rectangles with the GDI stretch sampler."""
    from PIL import Image
    station=manifest['missionSource']['stationController']
    with Image.open(out/manifest['bitmaps'][str(station['bitmap'])]['file']) as source:
        if source.size!=tuple(station['imageSize']):raise ValueError('Unqualified Mission station image size')
        for name,rect in zip(station['imageBank'],station['frameRects']):
            if name==str(station['bitmap']):continue
            size=(rect[2]-rect[0],rect[3]-rect[1]);stretch(source,size).save(out/(name+'.png'))
            manifest['bitmaps'][name]=dict(file=name+'.png',w=size[0],h=size[1],monochrome=False,
                derivedFrom=str(station['bitmap']),source='MISSION50:0551-05e9;37:0541;GDI stretch sampler')

    face=manifest['missionSource']['greenFaceController']
    for item in face['images']:
        with Image.open(out/manifest['bitmaps'][str(item['bitmap'])]['file']) as source:
            if source.size!=tuple(item['size']):raise ValueError('Unqualified Mission face image size')
            for name,size in zip(item['imageBank'],item['bankSizes']):
                if name==str(item['bitmap']):continue
                stretch(source,tuple(size)).save(out/(name+'.png'))
                manifest['bitmaps'][name]=dict(file=name+'.png',w=size[0],h=size[1],monochrome=False,
                    derivedFrom=str(item['bitmap']),source='MISSION10:049a-04b3;GDI stretch sampler')

    amoeba=manifest['missionSource']['amoebaController']
    with Image.open(out/manifest['bitmaps'][str(amoeba['bitmap'])]['file']) as image:
        if image.size!=tuple(amoeba['imageSize']):raise ValueError('Unqualified Mission amoeba image size')
        for flipped,bank in enumerate(amoeba['imageBanks']):
            source=image.transpose(Image.Transpose.FLIP_LEFT_RIGHT) if flipped else image
            for name,rect in zip(bank,amoeba['frameRects']):
                if name==str(amoeba['bitmap']):continue
                size=(rect[2]-rect[0],rect[3]-rect[1]);stretch(source,size).save(out/(name+'.png'))
                manifest['bitmaps'][name]=dict(file=name+'.png',w=size[0],h=size[1],monochrome=False,
                    derivedFrom=str(amoeba['bitmap']),source='MISSION3:056f-076e;37:0541;flip before GDI stretch sampler')

    tholian=manifest['missionSource']['tholianController']
    with Image.open(out/manifest['bitmaps'][str(tholian['bitmap'])]['file']) as image:
        if image.size!=tuple(tholian['images'][0]['size']):raise ValueError('Unqualified Mission Tholian image size')
        for name,rect in zip(tholian['imageBank'],tholian['frameRects']):
            if name==str(tholian['bitmap']):continue
            size=(rect[2]-rect[0],rect[3]-rect[1]);stretch(image,size).save(out/(name+'.png'))
            manifest['bitmaps'][name]=dict(file=name+'.png',w=size[0],h=size[1],monochrome=False,
                derivedFrom=str(tholian['bitmap']),source='MISSION7:06ce-076b;37:0541;GDI stretch sampler')

    red=manifest['missionSource']['redHumanoidController']
    with Image.open(out/manifest['bitmaps'][str(red['bitmap'])]['file']) as image:
        if image.size!=tuple(red['imageSize']):raise ValueError('Unqualified Mission humanoid image size')
        for flipped,bank in enumerate(red['imageBanks']):
            source=image.transpose(Image.Transpose.FLIP_LEFT_RIGHT) if flipped else image
            for name,rect in zip(bank,red['frameRects']):
                if name==str(red['bitmap']):continue
                size=(rect[2]-rect[0],rect[3]-rect[1]);stretch(source,size).save(out/(name+'.png'))
                manifest['bitmaps'][name]=dict(file=name+'.png',w=size[0],h=size[1],monochrome=False,
                    derivedFrom=str(red['bitmap']),source='MISSION2:05f2-074a;37:0541;flip before GDI stretch sampler')

    hand=manifest['missionSource']['energyHandController']
    with Image.open(out/manifest['bitmaps'][str(hand['bitmap'])]['file']) as image:
        if image.size!=tuple(hand['imageSize']):raise ValueError('Unqualified Mission energy image size')
        for name,rect in zip(hand['imageBank'],hand['frameRects']):
            size=(rect[2]-rect[0],rect[3]-rect[1]);stretch(image,size).save(out/(name+'.png'))
            manifest['bitmaps'][name]=dict(file=name+'.png',w=size[0],h=size[1],monochrome=False,
                derivedFrom=str(hand['bitmap']),source='MISSION13:08f7-099c;37:0541;GDI stretch sampler')

    cruiser=manifest['missionSource']['battlecruiserController']
    with Image.open(out/manifest['bitmaps'][str(cruiser['bitmap'])]['file']) as image:
        if image.size!=tuple(cruiser['imageSize']):raise ValueError('Unqualified Mission battlecruiser image size')
        for flipped,bank in enumerate(cruiser['imageBanks']):
            source=image.transpose(Image.Transpose.FLIP_LEFT_RIGHT) if flipped else image
            for name,rect in zip(bank,cruiser['frameRects']):
                if name==str(cruiser['bitmap']):continue
                size=(rect[2]-rect[0],rect[3]-rect[1]);stretch(source,size).save(out/(name+'.png'))
                manifest['bitmaps'][name]=dict(file=name+'.png',w=size[0],h=size[1],monochrome=False,
                    derivedFrom=str(cruiser['bitmap']),source='MISSION14:046b-099a;37:0541;flip before GDI stretch sampler')

    enterprise=manifest['missionSource']['enterpriseController']
    with Image.open(out/manifest['bitmaps'][str(enterprise['bitmap'])]['file']) as image:
        if image.size!=tuple(enterprise['imageSize']):raise ValueError('Unqualified Mission Enterprise image size')
        for branch in enterprise['banks']:
            for name,rect in zip(branch['images'],branch['rects']):
                if name==str(enterprise['bitmap']):continue
                size=(rect[2]-rect[0],rect[3]-rect[1]);stretch(image,size).save(out/(name+'.png'))
                manifest['bitmaps'][name]=dict(file=name+'.png',w=size[0],h=size[1],monochrome=False,
                    derivedFrom=str(enterprise['bitmap']),source='MISSION39:06db-076b;37:0541;GDI stretch sampler')


def mission_view(path):
    source=segments(path);data=source[129][0];code,relocations=source[21]
    def rgb(offset):return [(n&65535)>>8 for n in words(data,offset,3)]
    def polygon(offset,count,color_offset):
        return dict(points=pairs(words(data,offset,count*2)),
                    colors=[rgb(color_offset+i*6) for i in range(3)],
                    pointSource=f'130:{offset:04x}',colorSource=f'130:{color_offset:04x}')
    #22:3342..3497: top,left,right,bottom; the last point repeats the first.
    frame=[polygon(0x214,5,0x228),polygon(0x23a,5,0x24e),
           polygon(0x286,5,0x24e),polygon(0x260,5,0x274)]
    #The strips/stand are separate background sprites made in22:1f3e.
    console=[]
    for offset,count,color in [(0x166,6,0x17e),(0x184,5,0x198),(0x19e,5,0x1b2),
                               (0x1b8,5,0x1cc),(0x1d2,13,0x206)]:
        console.append(dict(points=pairs(words(data,offset,count*2)),rgb=rgb(color),
                            pointSource=f'130:{offset:04x}',colorSource=f'130:{color:04x}'))
    #Each15-way target calls one original episode constructor. Read the NE
    #relocations rather than infer episode identity from a nearby bitmap ID.
    factory=[]
    for index,target in enumerate(struct.unpack_from('<15H',code,0x1b25)):
        end=min([value for value in struct.unpack_from('<15H',code,0x1b25) if value>target]+[0x1ad2])
        calls=[]
        for off,value in sorted(relocations.items()):
            if target<=off<end and value[0]==0 and value[1] not in (1,22,93,94,130):
                calls.append(dict(segment=value[1],offset=f'{value[2]:04x}',instruction=f'22:{off-1:04x}'))
        constructor = [28,12,2,40,39,13,3,7,10,5,50,9,38,23,14][index]
        if not any(call['segment']==constructor and call['offset']=='0000' for call in calls):
            raise ValueError('Mission episode constructor no longer matches factory table')
        # Primary encounter art is selected by each class's original initializer.
        # These records are identity/composition evidence, not a motion script.
        loads=[[(3000,[6],'28:0114')],[(4230,[19],'12:0156')],
            [(4230,[1],'2:0397')],[(3000,[0],'40:0114')],
            [(3000,[1],'39:03da')],[(4230,[8],'13:03c6'),(4230,[9],'13:061f')],
            [(4230,[2],'3:0314')],[(3000,[8,9,10],'7:02ec')],
            [(4230,[10,11,12],'10:01b8')],[(3000,[7],'5:0114')],
            [(3000,[4],'50:02ce')],[(3000,[5],'9:0114')],
            [(4230,[13],'38:01c5')],[(3000,[3],'23:0114')],[(3000,[2],'14:046b')]][index]
        assets=[]
        for group,frames,at in loads:
            segment,offset=at.split(':');offset=int(offset,16)
            if source[int(segment)-1][0][offset]!=0x9a:
                raise ValueError('Original Mission resource call no longer matches '+at)
            assets.append(dict(group=group,frames=frames,bitmaps=[group+frame for frame in frames],source=at))
        factory.append(dict(index=index,target=f'22:{target:04x}',constructor=f'{constructor}:0000',
            primaryAssets=assets,calls=calls,bounds='fitted-frame' if index<2 else 'viewscreen',
            bottomInset=50 if index==5 else 0,boundsSource='22:1974' if index<2 else '22:19fb-1a12' if index==5 else '22:1ac4'))
    from mission_gdi import brushes
    enterprise_banks=[]
    for shrinking in [False,True]:
        rects=rectangle_sequence([0,0,162,43],[0,0,20,5] if shrinking else [0,0,324,86],18)
        enterprise_banks.append(dict(rects=rects,images=[str(3001) if i==0 else f'mission-bank-3001-{r[2]}x{r[3]}' for i,r in enumerate(rects)]))
    result=dict(sourceSha256=SOURCE_HASHES[path.name],referenceSize=[640,480],
        enterpriseController=dict(initializer='39:02dc-0912',controller='39:0913-13ca',bitmap=3001,imageSize=[162,43],
            banks=enterprise_banks,preparationSteps=72,preparationMilliseconds=4000,pathPoints=256,
            optionalSlots=words(source[97][0],0,2),fixedSlots=words(source[97][0],4,2),cueOffsetRange=22500,
            melt=dict(source='AD_MOD46:13da/1514/15e8/16c5/1a13/1a78',resolution=16,minimumChange=256,
                maximumMilliseconds=5000,librarySeed=1,brushes=brushes()),
            qualification='Original initializer/preparation/voice/path/bank/Done and Melt-change arithmetic at supplied callbacks. Native procedural brush lookup; one-pixel RGB128 phase and whole-module library RNG initialization remain qualified separately.'),
        frame=dict(depths=[1,4,8],polygons=frame,source='22:32da-3497'),
        contentRect=words(data,0x20c,4),contentRectSource='130:020c;22:32aa-32cf transforms both corners',
        aspectFitSource='22:3193-32a7 preserves4:3 inside available bounds, then centers',
        coordinateTransformSource='22:34d8-35eb: destOrigin+(point-sourceOrigin)*destSize/sourceSize',
        filledPolygonSource='22:35ec-3809: XPolygon.Open/AddPoints/Close; canvas.SetPenMode(0)/SetPenColor/PaintPoly',
        console=dict(polygons=console,source='22:1f3e-2dd1;22:2eca-2fe2',
            mirrorSource='22:2639/271f horizontal FlipCanvas;22:2f03-2f4a right rail;22:2f8b-2fe2 right stand',
            mirrorX=640,rasterQualification='Canvas polygon edges approximate the original Windows GDI raster/mask boundaries'),
        episodeFactory=dict(count=15,table='22:1b25',select='22:189a-18ba floor(random*15)',entries=factory),
        nomadMotion=dict(controller='28:019e-0585',bitmap=3006,
            bounds='fitted-frame',boundsSource='22:1974-198b',
            layeringSource='22:1923-1974;AD_MOD47:0373/DList InsertFirst or InsertAfter',
            layers=['behind-consoles','in-front-of-consoles'],
            wave=words(data,0x2fc,16),waveSource='130:02fc',
            horizontalStep=4,stepMilliseconds=25,wavePitch=8,
            lights=dict(sizes=pairs(words(data,0x31c,10)),positions=pairs(words(data,0x330,10)),
                colors=[rgb(0x344+i*6) for i in range(4)],offColor=rgb(0x530),milliseconds=300,
                source='28:058f-0737;130:031c/0330/0344/0530'),
            source='28:0248-029d;28:048f-0507',
            qualification='Source movement/clip/voice controller active; lamp shared-random consumption and complete module identity remain separate work'),
        plantController=dict(initializer='12:00dc-02c9',controller='12:02ca-0aa8',bitmap=4249,imageSize=[96,131],
            bounds='fitted-frame',boundsSource='22:1923-198b',flower=[84,13],flowerSource='12:03eb-0401',
            spores=dict(initializer='35:00f4-03c5',controller='35:03c6;49:0928/0bca',particleController='36:0000/0117/01fe',
                size=[64,64],count=125,origin=[10,46],velocityRect=[0,-4,4,1],jitter=[2,2],driftSteps=[0,15],lifetime=[10,35],
                source='12:0177-0252;35/36;97:0000-001f',stepMilliseconds=10,burstMilliseconds=2000,decayMilliseconds=3000,
                decayCountPerSecond=125,maskSource='49:0928 clears previous pixels then writes current pixels before49:0bca updates motion',
                compositeSource='35:053e-0756;AD_MOD21:03a8/03b4/03d8/03fc: SRCAND,NOTSRCCOPY,SRCPAINT makes white points',
                color=[255,255,255],qualification='Original persistent64x64 monochrome point mask; native full-module compositing is a separate comparison'),
            optionalSlots=[28,29],optionalSource='12:0656-06ce',triggerSlot=28,cueOffsetRange=45000,
            tailMilliseconds=2000,minimumBurstMarginMilliseconds=5000,
            flipSource='12:0445-055c: right-side plant mirrors body, flower/spore origins and only velocity X limits; then reinitializes particles',
            qualification='Full original12/35/36/49 initializer, mask draw order, motion, voice and completion at supplied callbacks; full Windows scheduling and native whole-module pixels remain separate qualifications'),
        botanyMotion=dict(controller='5:018c-0536',bitmap=3007,bounds='viewscreen',
            boundsSource='22:1a38-1a41/1ac4',wave=words(data,0x60,32),waveSource='130:0060',
            horizontalStep=4,stepMilliseconds=25,wavePitch=8,
            heading='left-to-right',headingSource='5:0269 XOR AX,AX overrides the preceding random draw',
            altitudeInset=20,voiceTailMilliseconds=1000,
            qualification='Source movement/voice/completion controller active and compared against complete bounded original-code traces'),
        planetKillerController=dict(controller='9:01dd-0726',bitmap=3005,bounds='viewscreen',
            wave=words(data,0xb6,32),waveSource='130:00b6',
            slots=words(source[56][0],0,5),slotsSource='57:0000;9:03b6-0518',
            relativeTargetRect=[71,26,187,26],targetSource='9:0161-019b;27:009b',
            masterEffectWhileCueSlot=16,masterEffectCue=sum(words(data,0x432+16*4,2)),
            scriptExpansion=dict(slot=4,followingSlots=[31]*4,
                followingCue=sum(words(data,0x432+31*4,2)),source='24:05bf-0678'),
            source='9:0219-0232;22:1757-1784',
            qualification='Source movement/voice/completion/beam requests active and compared against complete bounded original-code traces'),
        stationController=dict(controller='50:0213/06a2',bitmap=3004,imageSize=[175,118],
            source='50:02c3-02ce;50:0551-05e9;37:0541',
            frameRects=rectangle_sequence([0,0,29,19],[0,0,175,118],12),
            imageBank=[f'mission-bank-3004-{r[2]}x{r[3]}' if r[2:]!=[175,118] else '3004'
                for r in rectangle_sequence([0,0,29,19],[0,0,175,118],12)],
            preparationSteps=48,preparationSource='37:0496 count2*2*12;37:02ef completion on following call',
            zoomMilliseconds=2000,pathPoints=256,growthPoints=11,flightPoints=243,
            alignGrowthX=8,alignSource='27:0646 AND0xfff8 for first12 top-left positions',
            pathSource='50:080b-0993;27:012b Q16 linear;explicit junction/endpoints',
            cueOffsetRange=45000,tailMilliseconds=[1000,4000],minimumMilliseconds=5000,
            qualification='Full initializer/preparation/controller arithmetic qualified; arbitrary image-bank GDI raster comparison remains pending'),
        amoebaController=dict(initializer='3:0258-07f8',controller='3:07f9-0e66',bitmap=4232,imageSize=[112,92],
            frameRects=rectangle_sequence([0,0,18,15],[0,0,112,92],11)+[[0,0,115,94]],
            imageBanks=[[str(4232) if not flip and index==10 else f'mission-bank-4232-{flip}-{rect[2]}x{rect[3]}'
                for index,rect in enumerate(rectangle_sequence([0,0,18,15],[0,0,112,92],11)+[[0,0,115,94]])] for flip in range(2)],
            preparationSteps=48,growthMilliseconds=1500,growthFrames=11,pulseMilliseconds=300,
            optionalSlots=words(source[55][0],0,2),fixedSlots=words(source[55][0],4,2),
            slotSource='56:0000-0006;3:0b4e-0c90',tailMilliseconds=2000,cueOffsetRange=45000,
            motionSource='6:0099/01b4/03e1/04a2',flipSource='3:056f-0619 consumes one draw before banks',
            qualification='Full initializer/preparation/motion/voice/Done arithmetic; Windows callbacks and arbitrary preflipped GDI bank pixels not independently qualified'),
        tholianController=dict(initializer='7:0258-0802',controller='7:0803-0e35',bitmap=3008,
            images=[dict(bitmap=bitmap,size=list(size)) for bitmap,size in [(3008,(60,54)),(3009,(50,55)),(3010,(47,54))]],
            frameRects=rectangle_sequence([0,0,10,9],[0,0,60,54],12),
            imageBank=[str(3008) if index==11 else f'mission-bank-3008-{rect[2]}x{rect[3]}'
                for index,rect in enumerate(rectangle_sequence([0,0,10,9],[0,0,60,54],12))],
            resourceFrames=words(data,0xa4,3),optionalSlots=words(data,0xaa,2),
            preparationSteps=48,growthMilliseconds=1500,frameMilliseconds=100,
            cueOffsetRange=45000,tailMilliseconds=2000,motionSource='6:0099/01b4/03e1',
            doubleFlipSource='7:05d7-06a6: one choice, two identical horizontal flips per image/mask',
            qualification='Original initializer/bank/motion/voice/frame-selector/Done commands; Windows callback timing and arbitrary GDI bank raster pixels not independently qualified'),
        redHumanoidController=dict(initializer='2:02dc-0ab0',controller='2:0ab1-12f6',bitmap=4231,imageSize=[80,109],
            normalImage=dict(bitmap=4230,size=[73,109]),
            frameRects=rectangle_sequence([0,0,13,18],[0,0,80,109],12),
            imageBanks=[[str(4231) if not flip and index==11 else f'mission-bank-4231-{flip}-{rect[2]}x{rect[3]}'
                for index,rect in enumerate(rectangle_sequence([0,0,13,18],[0,0,80,109],12))] for flip in range(2)],
            preparationSteps=48,preparationMilliseconds=4000,growthMilliseconds=1200,
            optionalSlots=words(data,0x52,3),slotSource='130:0052-0056;2:0b9e-0c82',
            cueOffsetRange=45000,tailMilliseconds=2000,minimumMilliseconds=10000,
            starfieldDivisor=dict(minimum=15,maximum=100,dividend=85,denominator=8000),
            motionSource='6:0099/01b4/03e1',flipSource='2:05f2-06c4: one choice flips only4231 image/mask, not4230',
            qualification='Full original initializer/bank/motion/voice/Done arithmetic at supplied callbacks; Windows callback cadence and arbitrary preflipped GDI raster pixels remain independently unqualified'),
        energyHandController=dict(initializer='13:0300-0a55',controller='13:0a56-1161',bitmap=4238,imageSize=[69,81],
            normalImage=dict(bitmap=4239,size=[128,132]),
            frameRects=rectangle_sequence([0,0,32,33],[0,0,128,132],10),
            imageBank=[f'mission-bank-4238-{rect[2]}x{rect[3]}' for rect in rectangle_sequence([0,0,32,33],[0,0,128,132],10)],
            preparationSteps=40,growthMilliseconds=1500,growthDivisions=11,starfieldDivisor=100,
            optionalSlots=words(data,0x122,3),slotSource='130:0122-0126;13:0d3d-0dbb',
            cueOffsetRange=45000,extendDurationBelow=45000,bottomInset=50,
            motionSource='6:0099/01b4/03e1/04a2;13:0c0f-0ccd',
            qualification='Full original initializer/bank/motion/voice/Done arithmetic at supplied callbacks; Windows callback cadence and arbitrary GDI raster pixels remain independently unqualified'),
        battlecruiserController=dict(initializer='14:038b-0a39',controller='14:0a3a-128e',bitmap=3002,imageSize=[202,106],
            frameRects=rectangle_sequence([0,0,50,26],[0,0,202,106],8),
            imageBanks=[[str(3002) if not flip and index==7 else f'mission-bank-3002-{flip}-{rect[2]}x{rect[3]}'
                for index,rect in enumerate(rectangle_sequence([0,0,50,26],[0,0,202,106],8))] for flip in range(2)],
            slots=words(source[57][0],0,6),slotsSource='58:0000;14:0b55-0e40',
            preparationSteps=64,growthMilliseconds=1300,tailMilliseconds=3500,
            initialCueMilliseconds=2000,cueStepMilliseconds=5500,minimumCueGapMilliseconds=5000,
            target=[101,53],targetSource='14:0429-0459 full-size bitmap center, unchanged during growth',
            beamSlot=16,beamMilliseconds=100,beamSource='14:0a98-0b0c strict elapsed >100',
            projectile=dict(bitmap=4244,imageSize=[32,34],frames=[14,14],group=4230,
                controller='52:01b7/033e/04f8',cue=1911,maximum=2,spacingMilliseconds=500,durationMilliseconds=1000,
                source='14:129a-15ec;52:01b7-054b',
                placement='Top-left anchoring; start/follow uses viewport center, target is bottom+2*height; original6 motion',
                soundClock='52 uses one shared start timestamp for both projectile objects'),
            qualification='Full original14/52 initializer, bank, motion, voice, beam request and Done arithmetic at supplied callbacks; Windows callback cadence and arbitrary preflipped GDI bank pixels remain independently unqualified'),
        greenFaceController=dict(controller='10:01db-0550',initializer='10:0121-01da',
            images=[dict(bitmap=bitmap,size=list(size),
                bankSizes=[[w*n//4 for w in size] for n in range(1,9)],
                imageBank=[str(bitmap) if n==4 else f'mission-bank-{bitmap}-{size[0]*n//4}x{size[1]*n//4}' for n in range(1,9)])
                for bitmap,size in [(4240,(35,49)),(4241,(32,49)),(4242,(29,46))]],
            resourceFrames=words(data,0xfa,3),resourceSource='130:00f8-00fe;10:019a-01bd',
            optionalSlots=words(data,0x100,1),optionalSource='10:025a-02da;130:0100',
            cueOffsetRange=45000,starfieldDivisor=2000,
            starfieldSource='10:01cd;24:0402;22:1544-1553;49:04d4/02f4 signed depth-velocity divisor, not a callback delay',
            scaleDivisor=4,scaleCount=8,frameCount=3,
            qualification='Original stamp/cue/completion commands per invocation; full Windows callback/sound-device cadence and arbitrary GDI stretch pixels not independently qualified'),
        beams=dict(masterSource='22:1c43-1e40',controller='31:025d/049f/0798/0967',
            origins='viewscreen centerX ± trunc(width/8), bottomY',originDivisor=8,
            colors=[[(n&65535)>>8 for n in words(source[92][0],0x74+i*6,3)] for i in range(4)],
            colorSource='93:0074;22:1e48/1e5e',width=4,alignTarget=False,
            impactBitmaps=[4230+n for n in words(data,0x2ee,words(data,0x2f4,1)[0])],
            impactSource='130:02ee/02f4;31:03a8-03e0',impactMilliseconds=150,
            qualification='Source four-line geometry and impact frames; Windows GDI line rasterization requires separate native qualification'),
        cueSlots=[dict(base=words(data,0x432+i*4,2)[0],variant=words(data,0x432+i*4,2)[1],
            cue=sum(words(data,0x432+i*4,2))) for i in range(34)],
        curveGenerator=dict(source='4:0000-05ac;11:0000/00fd',
            weights=bezier_weights(),negativeCoordinateAdjustment=-1,rounding=32768,
            finalEndpointSource='40:0320-033c writes the final control point'),
        shipControllers={name:dict(controller=f'{segment}:018b',bitmap=bitmap,
            bounds='viewscreen',pathPoints=256,curveSource=f'{segment}:02a8-031d',
            durationTailMilliseconds=2000,cueOffsetRange=45000,poolSlots=words(source[92][0],0x50,4),
            optionalSlots=words(data,extra,3),
            direction='random-with-horizontal-flip' if name=='romulan' else 'right-to-left',
            qualification='Source movement/voice/completion controller active and compared against complete bounded original-code traces')
            for name,segment,bitmap,extra in [('romulan',40,3000,0x3a6),('klingon',23,3003,0x2c6)]},
        randomHelpers=dict(source='1:041d;27:0014',multiplier=0x15a4e35,increment=1,
            outputShift=16,outputMask=32767,rangeFormula='(draw <<16) % positiveBound',
            nonpositiveBoundConsumesDraw=False),
        encounterAudio=dict(pools={label:dict(slots=words(source[92][0],offset,count),
                weights=words(source[92][0],offset+count*2,count),source=f'93:{offset:04x}')
                for label,offset,count in [('general',0x38,6),('ships',0x50,4)]},
            balokOptionalSlots=words(data,0x398,3),balokOptionalSource='130:0398;38:0444-0484'),
        browserSupport=dict(encounters=list(range(15)),
            policy='All15 original factory identifiers are active; no substitute encounters or selection retries',
            qualification='Source encounter controllers qualified at supplied callbacks. Platform raster/callback and whole-module random-stream qualifications are documented separately'),
        cameraSelection=dict(initial='kirk',source='22:089b-08bd;22:1071-13d5',
            choices=['viewscreen']*5+['kirk']*3+['tube']*2,rejectPrevious=True,
            kirkForcedReturnDivisor=3,
            completion='Actor controller virtual Done(), not a fixed-duration camera movie'),
        closeupAudio=dict(source='22:0708-07e5;26:081b-0c1d',
            pools={label:dict(slots=words(source[92][0],offset,count),
                cues=[sum(words(data,0x432+slot*4,2)) for slot in words(source[92][0],offset,count)],
                weights=words(source[92][0],offset+count*2,count),source=f'93:{offset:04x}')
                for label,offset,count in [('kirk',0x28,4),('tube',0x60,5)]},
            forcedKirkReturnSlot=32,forcedKirkReturnCue=sum(words(data,0x432+32*4,2)),
            count=[1,2],initialTimeLimitMilliseconds=15000,separationMilliseconds=750,
            tailMilliseconds=[1000,6000],minimumMilliseconds=5000,
            qualifications=['Source timer can be extended by the actor pose/speech controller.',
                'No sound-device branch instead chooses 5000+random(10000) milliseconds.']))
    sound=path.with_name('ST_SND.DLL')
    if sound.exists():result['soundLengths']=sound_lengths(sound)
    return result


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('source',type=Path);parser.add_argument('--output',type=Path,required=True)
    args=parser.parse_args();data=mission_view(args.source/'MISSION.AD')
    args.output.parent.mkdir(parents=True,exist_ok=True)
    args.output.write_text(json.dumps(data,indent=2)+'\n')
    print(args.output)
