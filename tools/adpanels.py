"""Attach qualified native instrument artwork and original controller data."""
import hashlib
import json
from pathlib import Path
from PIL import Image
from admission import sound_lengths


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
