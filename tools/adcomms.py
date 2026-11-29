"""Attach source-qualified Communications controller/font/actor metadata."""
import hashlib
import json
from pathlib import Path

from admission import sound_lengths

TABLES=Path(__file__).with_name('startrek-comms-horta.json')
SUBSPACE=Path(__file__).with_name('startrek-comms-subspace.json')
GDI=Path(__file__).with_name('startrek-comms-gdi.json')
KLINGON=Path(__file__).with_name('startrek-comms-klingon.json')
BEAM=Path(__file__).with_name('startrek-comms-beam.json')
DIRECTOR=Path(__file__).with_name('startrek-comms-director.json')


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
    proof=json.loads(SUBSPACE.read_text())
    for fid,expected in proof['fontContracts'].items():
        if manifest['fonts'][fid]!=expected:raise ValueError('Communications Subspace font contract changed: '+fid)
    for rid,expected in proof['bitmapContract'].items():
        if any(manifest['bitmaps'][rid][key]!=value for key,value in expected.items()):
            raise ValueError('Communications Subspace bitmap bounds changed: '+rid)
    lengths=sound_lengths(source/'ST_SND.DLL')['milliseconds']
    for cue,expected in proof['subspace']['cueMilliseconds'].items():
        if lengths[cue]!=expected:raise ValueError('Communications Subspace sound length changed: '+cue)
    manifest['commsSource']['subspace']=proof['subspace']
    proof=json.loads(GDI.read_text())
    for rid,expected in proof['bitmapContract'].items():
        if any(manifest['bitmaps'][rid][key]!=value for key,value in expected.items()):
            raise ValueError('Communications Klingon original glyph bounds changed: '+rid)
    manifest['commsSource']['klingon']=proof['klingon']
    proof=json.loads(KLINGON.read_text())
    for name,expected in proof['sourceHashes'].items():
        if hashlib.sha256((source/name).read_bytes()).hexdigest()!=expected:
            raise ValueError('Communications Klingon hash requires qualified original '+name)
    if len(proof['hashByByte'])!=256 or any(not isinstance(n,int)or not 0<=n<=255 for n in proof['hashByByte']):
        raise ValueError('Original Klingon byte classification changed')
    manifest['commsSource']['klingon']['hashByByte']=proof['hashByByte']
    proof=json.loads(BEAM.read_text())
    for name,expected in proof['sourceHashes'].items():
        if hashlib.sha256((source/name).read_bytes()).hexdigest()!=expected:
            raise ValueError('Communications Beam requires qualified original '+name)
    for fid,expected in proof['fontContracts'].items():
        if manifest['fonts'][fid]!=expected:raise ValueError('Communications Beam font contract changed: '+fid)
    manifest['commsSource']['beam']=proof['beam']
    proof=json.loads(DIRECTOR.read_text())
    for name,expected in proof['sourceHashes'].items():
        if hashlib.sha256((source/name).read_bytes()).hexdigest()!=expected:
            raise ValueError('Communications director requires qualified original '+name)
    manifest['commsSource']['director']=proof['director']
