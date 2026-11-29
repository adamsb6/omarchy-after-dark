"""Read the original Tribbles controls and controller constants, without execution."""
import hashlib
import struct

from admission import sound_lengths

SOURCE_SHA256='583983304a73078b40af638d74ead2fecaa762ad169c2da8574f0ee75639d6fe'


def tribbles_data(source,resources):
    path=source/'TRIBBLE.AD'
    if hashlib.sha256(path.read_bytes()).hexdigest()!=SOURCE_SHA256:
        raise ValueError('Unqualified original1992 Tribbles binary')
    sliders={}
    for rid,name,count_expected in [(1,'reproduce',7),(2,'klingon',5)]:
        data=next(r.data for r in resources if r.type==1000 and r.id==rid)
        count,default=struct.unpack_from('<HH',data,22)
        if struct.unpack_from('<H',data)[0]!=1 or count!=count_expected or default>100:
            raise ValueError('Unexpected original Tribbles slider '+name)
        labels=[data[32+i*16:48+i*16].split(b'\0')[0].decode('cp1252')for i in range(count)]
        cuts=list(struct.unpack_from('<'+'H'*count,data,32+16*count))
        positions=[min(100,0 if i==0 else cuts[i-1]+1) for i in range(count)]
        selected=next((i for i,cut in enumerate(cuts)if default<=cut),count-1)
        positions[selected]=default
        sliders[name]=dict(default=default,labels=labels,annotations=cuts,legacyPositions=positions)
    lengths=sound_lengths(source/'ST_SND.DLL')
    cues={str(cue):lengths['milliseconds'][str(cue)]for cue in [1600,1601,1602,1603,1905]}
    return dict(version=1,sourceSha256=SOURCE_SHA256,
        source='TRIBBLE2 main/reset/height/audio,3 fall/birth/list,4 Klingon door',sliders=sliders,
        adultSlots=5,activeAdults=3,childSlots=2,heightColumns=1024,clearAtHeight=150,
        cueMilliseconds=cues,cueSourceSha256=lengths['sourceSha256'],
        soundDeadlines={str(cue):cues[str(cue)]+padding for cue,padding in [(1600,660),(1601,660),(1602,300),(1603,0)]},
        frameRects=[[0,0,67,64],[0,0,84,56],[0,0,63,54],[0,0,49,52],[0,0,66,60]],
        klingonRect=[0,0,135,71],klingonRevealStep=27,
        qualifications=dict(controller='Literal original instruction probes with logical Sprite/Background adapters',
            cadence='Modern50ms caller policy; original Windows callback cadence not established',
            raster='Dynamic Windows stretch and retained dirty-region raster require separate qualification'))


def tribbles_control_fields(resources,controls,metadata):
    fields=controls(resources)
    for field in fields:
        slider=metadata['sliders'].get(field['name'])
        if not slider:continue
        field.update(type='range',default=str(slider['default']),values=[],minimum=0,maximum=100,step=1,
            annotations=[dict(value=value,label=label)for value,label in zip(slider['annotations'],slider['labels'])],
            legacyValues={label:str(value)for label,value in zip(slider['labels'],slider['legacyPositions'])})
    return fields
