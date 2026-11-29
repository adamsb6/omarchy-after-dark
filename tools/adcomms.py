"""Attach source-qualified Communications controller/font/actor metadata."""
import hashlib
import json
from pathlib import Path

from admission import sound_lengths

TABLES=Path(__file__).with_name('startrek-comms-horta.json')


def attach_comms(source,manifest):
    proof=json.loads(TABLES.read_text())
    for name,expected in proof['sourceHashes'].items():
        if hashlib.sha256((source/name).read_bytes()).hexdigest()!=expected:
            raise ValueError('Communications offsets require qualified original '+name)
    if manifest['fonts']['104']!=proof['fontContract']:
        raise ValueError('Communications Horta font contract changed')
    for rid,expected in proof['bitmapContract'].items():
        if any(manifest['bitmaps'][rid][key]!=value for key,value in expected.items()):
            raise ValueError('Communications Horta actor bounds changed: '+rid)
    horta=proof['horta']
    length=sound_lengths(source/'ST_SND.DLL')['milliseconds']['1700']
    if length!=horta['cueMilliseconds']['1700']:
        raise ValueError('Communications Horta sound-length contract changed')
    manifest.setdefault('commsSource',{})['horta']=horta
