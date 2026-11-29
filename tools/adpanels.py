"""Attach the qualified Shuttle instrument and original scan controller data."""
import hashlib
import json
from pathlib import Path
from admission import sound_lengths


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
