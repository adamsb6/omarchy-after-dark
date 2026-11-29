"""Attach qualified native instrument artwork and original controller data."""
import hashlib
import json
import struct
from pathlib import Path
from PIL import Image
from admission import sound_lengths
from ne16 import NE


def attach_panels_director(source, manifest):
    path=source/'PANELS.AD'
    digest=hashlib.sha256(path.read_bytes()).hexdigest()
    if digest!='570d7284142c5d147223e5f3934955af11d061c2259e6d74686620c9df7261b5':
        raise ValueError('Ship Panels director offsets require the qualified original PANELS.AD')
    ne=NE(path);code=ne.segs[9]['data'];sizes=[]
    for offset in [0xc6a,0xccc,0xd23,0xd7b,0xdd3,0xe2b,0xe83,0xedb]:
        if code[offset]!=0x68 or code[offset+3]!=0x68:raise ValueError('Unexpected original size instruction')
        height,width=struct.unpack_from('<H',code,offset+1)[0],struct.unpack_from('<H',code,offset+4)[0];sizes.append([width,height])
    manifest['panelsDirectorSource']=dict(sourceSha256=digest,sizes=sizes,
        redrawSeconds=list(struct.unpack_from('<21H',ne.segs[16]['data'],0xf0)),
        source='PANELS10:045e..04e1 eight-swap permutation;0959..0b6b full-frame director;0b6c..0f2b constructor/placement/init;0f3b..103d redraw/point')


def attach_engineering(source, out, manifest):
    proof=json.loads(Path(__file__).with_name('startrek-panels-engineering.json').read_text())
    if hashlib.sha256((source/'PANELS.AD').read_bytes()).hexdigest()!=proof['sourceHashes']['PANELS.AD']:
        raise ValueError('Engineering offsets require the qualified original PANELS.AD')
    for key,asset in proof['assets'].items():
        if hashlib.sha256((out/asset['file']).read_bytes()).hexdigest()!=asset['sha256']:
            raise ValueError('Engineering artwork differs from its qualified native extraction')
        manifest['bitmaps'][key]=dict(file=asset['file'],w=asset['w'],h=asset['h'],monochrome=False)
    lengths=sound_lengths(source/'ST_SND.DLL')['milliseconds']
    cells=[]
    for original in proof['cells']:
        cell=dict(original);rows={}
        for x,y in cell['mask']:rows.setdefault(y,[]).append(x)
        cell['spans']=[[min(xs),y,max(xs)-min(xs)+1]for y,xs in sorted(rows.items())];cells.append(cell)
    manifest['engineeringSource']=dict(body='engineering',cells=cells,strip=proof['strip'],clip=proof['clip'],
        palette={key:'#'+''.join(f'{channel:02x}'for channel in value)for key,value in proof['palette'].items()},
        cueMilliseconds={str(k):lengths[str(k)]for k in [1002,1204,1305,1400,1401,1402,1403,1404,1913]},
        source='PANELS6:0000..251b initializer,251c..357e tick;82 constructor RNG draws,50ms minimum,104 persistent indicators,96x6 strip and original shuffled seven-voice queue')


def attach_spocks_screen(source, out, manifest):
    proof=json.loads(Path(__file__).with_name('startrek-panels-spock.json').read_text())
    if hashlib.sha256((source/'PANELS.AD').read_bytes()).hexdigest()!=proof['sourceHashes']['PANELS.AD']:
        raise ValueError('SpockScreen offsets require the qualified original PANELS.AD')
    for key,asset in proof['assets'].items():
        if hashlib.sha256((out/asset['file']).read_bytes()).hexdigest()!=asset['sha256']:
            raise ValueError('SpockScreen artwork differs from its qualified native extraction')
        manifest['bitmaps'][key]=dict(file=asset['file'],w=asset['w'],h=asset['h'],monochrome=False)
    colour=lambda rgb:'#'+''.join(f'{c:02x}'for c in rgb)
    lengths=sound_lengths(source/'ST_SND.DLL')['milliseconds']
    manifest['spocksScreenSource']=dict(body='spocks-screen',phases=[f'spocks-screen-phase-{i}'for i in range(4)],
        lamps=[dict(rect=lamp['rect'],inner=lamp['inner'],bright=colour(lamp['brightRGB']),
            edge=colour(lamp['edgeRGB']),off=colour(lamp['offRGB']))for lamp in proof['lamps']],
        cueMilliseconds={key:lengths[key]for key in ['1107','1108','1500','1501','1308']},
        source='PANELS12:0540..1b4b initializer,1b4c..281d tick;4 palette phases,21 lamps,50ms indexed/64ms fallback clock and original beep/voice sequencing')


def attach_shuttle(source, out, manifest):
    if hashlib.sha256((source/'PANELS.AD').read_bytes()).hexdigest()!='570d7284142c5d147223e5f3934955af11d061c2259e6d74686620c9df7261b5':
        raise ValueError('Shuttle controller offsets require the supplied 1992 PANELS.AD')
    proof = json.loads(Path(__file__).with_name('startrek-panels-shuttle.json').read_text())
    if hashlib.sha256((out/proof['bitmap']).read_bytes()).hexdigest()!=proof['sha256']:
        raise ValueError('Shuttle background differs from its qualified extraction')
    manifest['bitmaps']['shuttle'] = dict(file=proof['bitmap'],w=300,h=300,monochrome=False)
    lengths = sound_lengths(source/'ST_SND.DLL')
    manifest['shuttleSource'] = dict(background='shuttle',plot=[55,50,255,250],
        sprite=[95,50,200,250],initialPosition=10,initialVelocity=10,
        cueMilliseconds={key:lengths['milliseconds'][key] for key in ('1104','1108')},
        source='PANELS11:1381..1839; 10ms minimum callback interval, position1..83, velocity±2/±10',
        backgroundSha256=proof['sha256'])


def attach_clock(source, out, manifest):
    proof=json.loads(Path(__file__).with_name('startrek-panels-clock.json').read_text())
    if manifest['fonts']['105']!=proof['font105']:
        raise ValueError('Chronometer font metrics differ from the qualified source')
    font=out/manifest['bitmaps'][manifest['fonts']['105']['bitmap']]['file']
    with Image.open(font) as image:
        if hashlib.sha256(image.convert('RGBA').tobytes()).hexdigest()!=proof['fontPixelsSha256']:
            raise ValueError('Chronometer glyphs differ from the qualified source')
    for key,asset in proof['assets'].items():
        if hashlib.sha256((out/asset['file']).read_bytes()).hexdigest()!=asset['sha256']:
            raise ValueError('Chronometer artwork differs from its recorded extraction')
        manifest['bitmaps'][key]=dict(file=asset['file'],w=asset['w'],h=asset['h'],monochrome=False)
    manifest['clockSource']=dict(body='chronometer',wheels=[f'clock-wheel-{i}' for i in range(6)],
        x=[353,330,150,127,105,92],wraps=[-60,-4,-60,-4,-88,52,0],
        lamps={'1':'clock-lamp-1','2':'clock-lamp-2'},lampPositions=[[127,28],[319,28]],
        initialLamps=[2,2],clip=[90,80,370,98],
        cueMilliseconds=sound_lengths(source/'ST_SND.DLL')['milliseconds']['1103'],
        source='PANELS2:1fdd..2513; 12-hour wheels,14px/s timer and mechanical carry')


def attach_intercom(source, out, manifest):
    proof=json.loads(Path(__file__).with_name('startrek-panels-intercom.json').read_text())
    for key,asset in proof['assets'].items():
        if hashlib.sha256((out/asset['file']).read_bytes()).hexdigest()!=asset['sha256']:
            raise ValueError('Intercom artwork differs from its qualified native extraction')
        manifest['bitmaps'][key]=dict(file=asset['file'],w=asset['w'],h=asset['h'],monochrome=False)
    lengths=sound_lengths(source/'ST_SND.DLL')['milliseconds']
    manifest['intercomSource']=dict(body='intercom',switches=['intercom-switch-0','intercom-switch-1'],
        switchRect=[170,165,192,204],cueMilliseconds={str(k):lengths[str(k)] for k in [1910,1106,1301,1302,1303,1304,1305,1306]},
        source='PANELS8:0c65..0db9 initialization,0dba..1152 tick;100ms switch clock and original shuffled six-voice cycle')


def attach_coolant(source, out, manifest):
    proof=json.loads(Path(__file__).with_name('startrek-panels-coolant.json').read_text())
    for key,asset in proof['assets'].items():
        if hashlib.sha256((out/asset['file']).read_bytes()).hexdigest()!=asset['sha256']:
            raise ValueError('Coolant artwork differs from its qualified native extraction')
        manifest['bitmaps'][key]=dict(file=asset['file'],w=asset['w'],h=asset['h'],monochrome=False)
    colour=lambda rgb:'#'+''.join(f'{c:02x}' for c in rgb)
    lengths=sound_lengths(source/'ST_SND.DLL')['milliseconds']
    manifest['coolantSource']=dict(body='coolant',barRows=proof['barRows'],orange=colour(proof['orange']),
        lampDark=list(map(colour,proof['lampDark'])),lampBright=list(map(colour,proof['lampBright'])),
        cueMilliseconds={str(k):lengths[str(k)] for k in [1906,1108,1110]},
        source='PANELS4:0202..1288 initializer,1291..1805 tick;50ms minimum callback,four bounded random-walk bars and original thresholds')


def attach_m5(source, out, manifest):
    proof=json.loads(Path(__file__).with_name('startrek-panels-m5.json').read_text())
    if hashlib.sha256((source/'PANELS.AD').read_bytes()).hexdigest()!=proof['sourceHashes']['PANELS.AD']:
        raise ValueError('M-5 controller requires the qualified original PANELS.AD')
    for key,asset in proof['assets'].items():
        if hashlib.sha256((out/asset['file']).read_bytes()).hexdigest()!=asset['sha256']:
            raise ValueError('M-5 artwork differs from its qualified native extraction')
        manifest['bitmaps'][key]=dict(file=asset['file'],w=asset['w'],h=asset['h'],monochrome=False)
    colour=lambda rgb:'#'+''.join(f'{c:02x}' for c in rgb)
    lengths=sound_lengths(source/'ST_SND.DLL')['milliseconds']
    manifest['m5Source']=dict(body='m5',sphereRect=proof['sphereRect'],
        sphereBanks={f"{bank['flipX']}{bank['flipY']}{bank['blue']}":bank['key'] for bank in proof['sphereBanks']},
        lights=[dict(rect=light['rect'],colour=colour(light['nativeRGB'])) for light in proof['lights']],
        cueMilliseconds={key:lengths[key] for key in ['1100','1101','1110']},
        source='PANELS13:052f..28f7 initializer,28f8..2cc8 tick;50ms minimum callback,33 indicators,original3600 sphere axis/palette phases')


def attach_food(source, out, manifest):
    proof=json.loads(Path(__file__).with_name('startrek-panels-food.json').read_text())
    if hashlib.sha256((source/'PANELS.AD').read_bytes()).hexdigest()!=proof['sourceHashes']['PANELS.AD']:
        raise ValueError('Food Dispenser requires the qualified original PANELS.AD')
    for key,asset in proof['assets'].items():
        if hashlib.sha256((out/asset['file']).read_bytes()).hexdigest()!=asset['sha256']:
            raise ValueError('Food artwork differs from its qualified extraction')
        manifest['bitmaps'][key]=dict(file=asset['file'],w=asset['w'],h=asset['h'],monochrome=False)
    manifest['foodSource']=dict(body='food-dispenser',props='food-props',buttons=[f'food-button-{i}' for i in range(5)],
        lamps=['food-lamp-0','food-lamp-1'],cueMilliseconds={'1905':sound_lengths(source/'ST_SND.DLL')['milliseconds']['1905']},
        source='PANELS7:03a5..1c0c initializer,1c0d..2675 ten-phase controller;5:0116..0520 original random food-background callback')
