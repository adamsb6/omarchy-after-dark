#!/usr/bin/env python3
"""Render a repeatable Star Trek reference frame with the production renderer.

Uses installed Chromium headlessly. No live desktop, settings, audio or lock
integration is used. Downloaded reference recordings stay outside the repository.
"""
import argparse
import base64
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
import json
from pathlib import Path
import re
import shutil
import subprocess
import tempfile
from threading import Thread

ROOT = Path(__file__).resolve().parents[1]


def snapshot(module, output, seconds=15, width=640, height=360, seed=1992, options=None, actions=None, brain_pose=None, kirk_pose=None, tube_pose=None,tube_effects=None,clock_pose=None,kirk_background=None,m5_pose=None,spocks_pose=None,engineering_pose=None,food_pose=None,space_sky=None,enterprise33_pose=None,comms_pose=None,space_ships_pose=None,space_background=None):
    from PIL import Image
    chromium = shutil.which('chromium') or shutil.which('chromium-browser')
    if not chromium:
        raise RuntimeError('Chromium is required for reference snapshots')
    if not (ROOT / 'all/art/startrek' / module / 'index.json').is_file():
        raise ValueError('Unknown Star Trek module: ' + module)
    settings = dict(options or {}, module=module)
    actions = list(actions or [])
    if any(not isinstance(action, dict) or not isinstance(action.get('at'), (int, float))
           or not 0 <= action['at'] <= seconds or not isinstance(action.get('key'), str)
           for action in actions):
        raise ValueError('Actions must contain a numeric at time and a key string')
    actions.sort(key=lambda action: action['at'])
    if brain_pose is not None and (module != 'brain-cells' or len(brain_pose) != 4
            or not all(isinstance(value, int) for value in brain_pose)
            or not 0 <= brain_pose[0] < 22 or not 0 <= brain_pose[3] <= 10):
        raise ValueError('Brain pose requires brain-cells and integer STATE X Y WHITE (state0–21, white0–10)')
    if kirk_pose is not None and (module!='mission' or len(kirk_pose)!=3 or not 1<=kirk_pose[0]<=21
            or any(value not in [0,1] for value in kirk_pose[1:]) or brain_pose is not None):
        raise ValueError('Kirk pose requires mission and POSE EYES MOUTH (pose1–21, flags0/1)')
    if tube_pose is not None and (module!='mission' or len(tube_pose)!=3 or not 0<=tube_pose[0]<=4
            or not 0<=tube_pose[1]<=3 or tube_pose[2] not in [0,1] or brain_pose is not None or kirk_pose is not None):
        raise ValueError('Tube pose requires mission and HEAD ARM SLEEVE (0–4,0–3,0–1)')
    if tube_effects is not None and (tube_pose is None or len(tube_effects)!=3 or any(value not in [0,1] for value in tube_effects[:2]) or not 0<=tube_effects[2]<=8):
        raise ValueError('Tube effects require a direct Tube pose and LAMPS SURFACES PALETTE_CALLS (0/1,0/1,0–8)')
    if kirk_background is not None and (kirk_pose is None or not isinstance(kirk_background,dict)
            or len(kirk_background.get('consoles',[]))!=4 or any(len(p.get('grid',[]))!=42 for p in kirk_background['consoles'])):
        raise ValueError('Kirk background requires a direct pose and four42-cell console grids')
    if clock_pose is not None and (module!='ship-panels' or len(clock_pose)!=8 or any(not isinstance(v,int) for v in clock_pose)
            or any(not low<=value<=80 for low,value in zip([-60,-4,-60,-4,-88,52],clock_pose[:6]))
            or any(value not in [1,2] for value in clock_pose[6:])
            or any(value is not None for value in [brain_pose,kirk_pose,tube_pose])):
        raise ValueError('Clock pose requires ship-panels, six wheel tops, and two lamp states1/2')
    if m5_pose is not None and (module!='ship-panels' or not isinstance(m5_pose,dict)
            or len(m5_pose.get('lights',[]))!=33 or len(m5_pose.get('flip',[]))!=2
            or any(v not in [0,1] for v in [*m5_pose.get('lights',[]),*m5_pose.get('flip',[]),m5_pose.get('blue')])
            or any(value is not None for value in [brain_pose,kirk_pose,tube_pose,clock_pose,kirk_background])):
        raise ValueError('M-5 pose requires ship-panels with33 light flags, two flip flags and a blue palette flag')
    if spocks_pose is not None and (module!='ship-panels' or not isinstance(spocks_pose,dict)
            or len(spocks_pose.get('lamps',[]))!=21 or any(v not in [0,1]for v in spocks_pose['lamps'])
            or spocks_pose.get('drawPhase') not in range(4)
            or any(value is not None for value in [brain_pose,kirk_pose,tube_pose,clock_pose,kirk_background,m5_pose])):
        raise ValueError('SpockScreen pose requires ship-panels with21 lamp flags and drawPhase0..3')
    if engineering_pose is not None and (module!='ship-panels' or not isinstance(engineering_pose,dict)
            or len(engineering_pose.get('cells',[]))!=104 or any(v not in [0,1,2,3,9,11,12,14]for v in engineering_pose['cells'])
            or len(engineering_pose.get('strip',[]))!=4 or engineering_pose['strip'][0] not in range(133,145)
            or engineering_pose['strip'][1:]!=[150,engineering_pose['strip'][0]+96,156]
            or any(value is not None for value in [brain_pose,kirk_pose,tube_pose,clock_pose,kirk_background,m5_pose,spocks_pose])):
        raise ValueError('Engineering pose requires ship-panels with104 cell colors and original strip bounds')
    if food_pose is not None and (module!='ship-panels' or not isinstance(food_pose,dict)
            or len(food_pose.get('doors',[]))!=3 or any(len(r)!=4 or r[0]!=39+145*i or r[2]!=r[0]+117 or not -34<=r[1]<=26 or r[3]!=r[1]+65 for i,r in enumerate(food_pose['doors']))
            or len(food_pose.get('contents',[]))!=3 or any(v is not None and (len(v)!=2 or v[0] not in range(1,5) or v[1] not in range(5)) for v in food_pose['contents'])
            or len(food_pose.get('lamps',[]))!=12 or any(v not in [0,1] for v in food_pose['lamps'])
            or len(food_pose.get('rect',[]))<2 or food_pose['rect'][0] not in [121,266,411] or not 98<=food_pose['rect'][1]<=200
            or food_pose.get('frame') not in range(5) or not 0<=food_pose.get('shadowEnd',-1)<=22
            or any(v is not None for v in [brain_pose,kirk_pose,tube_pose,clock_pose,m5_pose,spocks_pose,engineering_pose])):
        raise ValueError('Food pose requires three original door rectangles/food choices,twelve lamps and a source button pose')
    if space_sky is not None and (module!='space' or not isinstance(space_sky,dict)
            or space_sky.get('width')!=width or space_sky.get('height')!=height
            or space_sky.get('colour') not in range(4)
            or not isinstance(space_sky.get('clouds'),list) or len(space_sky['clouds'])>60
            or not isinstance(space_sky.get('stars'),list) or len(space_sky['stars'])>20000
            or any(value is not None for value in [brain_pose,kirk_pose,tube_pose,tube_effects,clock_pose,kirk_background,m5_pose,spocks_pose,engineering_pose,food_pose])):
        raise ValueError('Space sky requires a bounded Space state matching the requested viewport,without another frozen pose')
    if enterprise33_pose is not None and (module not in ['space','tholian-web'] or not isinstance(enterprise33_pose,dict)
            or not re.fullmatch(r'#[0-9a-fA-F]{6}',enterprise33_pose.get('background','#000000'))
            or not 1<=len(enterprise33_pose.get('views',[]))<=24
            or any(not isinstance(v,dict) or v.get('kind') not in ['front','side'] or v.get('phase') not in [0,1,2]
                or v.get('flip',False) not in [False,True] or v.get('masked',False) not in [False,True]
                or any(not isinstance(v.get(k),int) or not -4096<=v[k]<=4096 for k in ['x','y']) for v in enterprise33_pose.get('views',[]))
            or any(v is not None for v in [brain_pose,kirk_pose,tube_pose,tube_effects,clock_pose,kirk_background,m5_pose,spocks_pose,engineering_pose,food_pose,space_sky])):
        raise ValueError('XEnterprise pose requires Space/Tholian, a bounded list of original views, and no other frozen pose')
    if comms_pose is not None:
        rectangle=lambda value:isinstance(value,list)and len(value)==4 and all(isinstance(v,int)and -8192<=v<=8192 for v in value)
        horta=(isinstance(comms_pose,dict)and comms_pose.get('kind')=='horta')
        subspace=(isinstance(comms_pose,dict)and comms_pose.get('kind')=='subspace')
        klingon=(isinstance(comms_pose,dict)and comms_pose.get('kind')=='klingon')
        beam=(isinstance(comms_pose,dict)and comms_pose.get('kind')=='beam')
        beam_valid=False
        if beam and rectangle(comms_pose.get('bounds')):
            left,top,right,bottom=comms_pose['bounds']
            beam_valid=(0<right-left<=2048 and 0<bottom-top<=1024 and comms_pose.get('fontId')in['101','103']
                and isinstance(comms_pose.get('lines'),list)and len(comms_pose['lines'])<=2048
                and all(isinstance(line,str)and len(line)<=2048 for line in comms_pose['lines'])
                and sum(map(len,comms_pose['lines']))<=2048
                and isinstance(comms_pose.get('texturePixels'),list)and len(comms_pose['texturePixels'])==(right-left)*8
                and all(isinstance(row,list)and len(row)==3 and all(isinstance(v,int)for v in row)
                    and left<=row[0]<right and top<=row[1]<top+8 and 0<=row[2]<=255 for row in comms_pose['texturePixels'])
                and isinstance(comms_pose.get('beam'),dict)and comms_pose['beam'].get('offset')==10
                and isinstance(comms_pose['beam'].get('palette'),list)and len(comms_pose['beam']['palette'])==240
                and all(isinstance(rgb,list)and len(rgb)==3 and all(isinstance(v,int)and 0<=v<=65535 for v in rgb)
                    for rgb in comms_pose['beam']['palette']))
        if (module!='communications' or not(horta or subspace or klingon or beam)
                or comms_pose.get('width')!=width or comms_pose.get('height')!=height
                or beam and not beam_valid
                or horta and(comms_pose.get('direction')not in [0,1]
                or not isinstance(comms_pose.get('visible'),list)or len(comms_pose['visible'])>2048
                or any(not isinstance(row,dict)or not rectangle(row.get('rect'))or not rectangle(row.get('clip'))
                       or row.get('glyph')is not None and(not isinstance(row['glyph'],str)or len(row['glyph'])!=1)for row in comms_pose['visible'])
                or any(not isinstance(comms_pose.get(actor),dict)or not rectangle(comms_pose[actor].get('rect'))
                       or not rectangle(comms_pose[actor].get('image'))for actor in ['horta','redshirt']))
                or (subspace or klingon)and(not isinstance(comms_pose.get('commands'),list)or len(comms_pose['commands'])>5000
                    or any(not isinstance(row,dict)or row.get('kind')not in (['copy','fill','text']if klingon else['image','fill','text'])
                        or row['kind']=='image'and(row.get('rid')!='2605'or not rectangle(row.get('rect')))
                        or row['kind']=='copy'and(row.get('source')not in ['canvas1','canvas2']or row.get('target')not in ['screen','canvas2']
                            or not rectangle(row.get('sourceRect'))or not rectangle(row.get('destRect'))
                            or row['sourceRect'][0]<0 or row['sourceRect'][1]<0
                            or row['sourceRect'][2]>(281 if row['source']=='canvas1'else 86)
                            or row['sourceRect'][3]>(35 if row['source']=='canvas1'else 108)
                            or row['sourceRect'][2]-row['sourceRect'][0]!=row['destRect'][2]-row['destRect'][0]
                            or row['sourceRect'][3]-row['sourceRect'][1]!=row['destRect'][3]-row['destRect'][1])
                        or row['kind']=='fill'and not rectangle(row.get('rect'))
                        or row['kind']=='text'and(row.get('font')not in ['101','103']or not isinstance(row.get('text'),str)
                            or len(row['text'])>2048 or not rectangle((row.get('xy')or[])*2))
                        or row['kind']in ['fill','text']and row.get('colour')not in [[0,0,0],[65535,65535,65535],[65280,48128,4352],[65280,0,0]]
                        for row in comms_pose['commands']))
                or any(v is not None for v in [brain_pose,kirk_pose,tube_pose,tube_effects,clock_pose,kirk_background,m5_pose,spocks_pose,engineering_pose,food_pose,space_sky,enterprise33_pose])):
            raise ValueError('Communications pose requires bounded Horta, Subspace, Klingon or Beam data matching the viewport and no other frozen pose')
    if space_ships_pose is not None and (module!='space' or not isinstance(space_ships_pose,dict)
            or not re.fullmatch(r'#[0-9a-fA-F]{6}',space_ships_pose.get('background','#000000'))
            or not isinstance(space_ships_pose.get('ships'),list) or len(space_ships_pose['ships'])>16
            or any(not isinstance(s,dict) or s.get('factory') not in range(13)
                or not isinstance(s.get('rect'),list) or len(s['rect'])!=4
                or any(not isinstance(v,int)or not -4096<=v<=4096 for v in s['rect'])
                or s.get('flip',0) not in [0,1]or s.get('verticalFlip',0)not in [0,1]
                or len(s.get('lamps',[0]*5))!=5 or any(v not in range(5)for v in s.get('lamps',[0]*5))
                or s.get('warpPart',0)not in range(3)or s.get('paintFlip',0)not in [0,1]
                or not isinstance(s.get('meltLevel',0),int)or not 0<=s.get('meltLevel',0)<=65535
                or not isinstance(s.get('meltSeed',1),int)or not 0<=s.get('meltSeed',1)<=0xffffffff
                or not isinstance(s.get('heading',0),int)or not -1<=s.get('heading',0)<=19
                or s.get('frame',0)not in range(14)or s.get('direction',0)not in [0,1]
                or s.get('phase',0)not in range(3)or s.get('borgPhase',0)not in range(3)for s in space_ships_pose.get('ships',[]))
            or any(v is not None for v in [brain_pose,kirk_pose,tube_pose,tube_effects,clock_pose,kirk_background,m5_pose,spocks_pose,engineering_pose,food_pose,space_sky,enterprise33_pose,comms_pose])):
        raise ValueError('Space ships pose requires bounded original actor states and no other frozen pose')
    background_url = None
    if space_background is not None:
        if space_ships_pose is None: raise ValueError('Space background requires a frozen Space ship pose')
        with Image.open(space_background) as image:
            if image.format != 'PNG' or image.size != (width,height): raise ValueError('Space background must be a PNG matching the viewport')
        background_url = 'data:image/png;base64,'+base64.b64encode(Path(space_background).read_bytes()).decode('ascii')
    script = '''<!doctype html><meta charset="utf-8"><style>
html,body{margin:0;background:black;overflow:hidden}canvas{display:block}
</style><canvas id="frame" width="WIDTH" height="HEIGHT"></canvas>
<script src="/all/ad.js"></script><script>
let seed=SEED; Math.random=()=>{seed=(Math.imul(seed,1664525)+1013904223)>>>0;return seed/4294967296};
const RealDate=Date, epoch=RealDate.UTC(1992,8,8,12,0,0);
globalThis.Date=class extends RealDate{constructor(...args){super(...(args.length?args:[epoch]))}static now(){return epoch}};
const setting=SETTINGS;
AfterDark.define=()=>{};
AfterDark.setting=(_,name)=>setting[name]??null;
</script><script src="/all/modules/startrek.js"></script><script>
(async()=>{
 try {
  if(innerWidth!==WIDTH || innerHeight!==HEIGHT)throw Error('Unexpected viewport '+innerWidth+'x'+innerHeight);
  const base='/all/art/startrek/'+setting.module;
  const data=await (await fetch(base+'/index.json')).json(), images={};
  await Promise.all(Object.entries(data.bitmaps).map(([id,meta])=>new Promise((resolve,reject)=>{
   const image=new Image(); image.onload=()=>{images[id]=image;resolve()};image.onerror=reject;image.src=base+'/'+meta.file;
  })));
  const audio=(await (await fetch('/desktop/audio-manifests.json')).json()).modules['star-trek-'+setting.module]?.cues||{};
  let sim;const playing=new Map();
  // Preserve original clip durations in state transitions without emitting
  // any sound. A missing catalogue incorrectly shortened result screens.
  window.AfterDarkAudio={catalog:()=>Object.entries(audio).map(([id,cue])=>({id,...cue})),
   effect:(id)=>{playing.set(String(id),(sim?.t||0)+(audio[id]?.duration||0));return Promise.resolve(true)},
   isPlaying:id=>(playing.get(String(id))||0)>(sim?.t||0)};
  sim=new AfterDarkStarTrek({});sim.loaded(data,images);sim.resize(WIDTH,HEIGHT);
  if(setting.module==='communications')sim.commsDirectorEpoch=()=>SEED>>>0;
  if(setting.module==='spock')sim.spockSourceEpoch=()=>SEED>>>0;
  const ctx=document.getElementById('frame').getContext('2d');
  const actions=ACTIONS,brainPose=BRAIN_POSE,kirkPose=KIRK_POSE,tubePose=TUBE_POSE,tubeEffects=TUBE_EFFECTS,clockPose=CLOCK_POSE,kirkBackground=KIRK_BACKGROUND,m5Pose=M5_POSE,spocksPose=SPOCKS_POSE,engineeringPose=ENGINEERING_POSE,foodPose=FOOD_POSE,spaceSky=SPACE_SKY,enterprise33Pose=ENTERPRISE33_POSE,commsPose=COMMS_POSE,spaceShipsPose=SPACE_SHIPS_POSE;let action=0;
  if(spaceShipsPose){
   ctx.fillStyle=spaceShipsPose.background||'#000000';ctx.fillRect(0,0,WIDTH,HEIGHT);ctx.imageSmoothingEnabled=false;
   if(SPACE_BACKGROUND){const original=new Image();original.src=SPACE_BACKGROUND;await original.decode();ctx.drawImage(original,0,0);}
   for(const pose of spaceShipsPose.ships){const ship=sim.spaceShipCreate(pose.factory);Object.assign(ship,pose,{active:1});
    if(ship.factory===12){ship.level=pose.meltLevel??0;sim.spaceMeltProgram({librarySeed:pose.meltSeed??1},ship);}
    if(ship.enterprise)ship.enterprise.phase=pose.phase||0;sim.spaceShipPaint(ctx,ship,{seed:0},0,false);}
  }else if(commsPose){
   ctx.imageSmoothingEnabled=false;
   if(commsPose.kind==='beam'){
    const b=commsPose.bounds;sim.drawCommsBeam(ctx,{...commsPose,width:b[2]-b[0],height:b[3]-b[1],font:data.fonts[commsPose.fontId],beam:{...commsPose.beam,start:4,count:232,offset:10}});
   }else if(commsPose.kind==='horta')sim.drawCommsHorta(ctx,commsPose);else if(commsPose.kind==='klingon')sim.drawCommsKlingon(ctx,commsPose);else sim.drawCommsSubspace(ctx,commsPose);
  }else if(enterprise33Pose){
   ctx.fillStyle=enterprise33Pose.background||'#000000';ctx.fillRect(0,0,WIDTH,HEIGHT);ctx.imageSmoothingEnabled=false;
   for(const view of enterprise33Pose.views)ctx.drawImage(sim.enterprise33Frame(view.kind,view.phase,!!view.flip,!!view.masked),view.x,view.y);
  }else if(spaceSky){
   ctx.imageSmoothingEnabled=false;sim.spacePaintSky(ctx,spaceSky);
  }else if(foodPose){
   ctx.imageSmoothingEnabled=false;ctx.translate(1,1);sim.drawFood(ctx,foodPose);
  }else if(engineeringPose){
   ctx.imageSmoothingEnabled=false;ctx.translate(1,1);sim.drawEngineering(ctx,{...engineeringPose,revision:0});
  }else if(spocksPose){
   ctx.imageSmoothingEnabled=false;ctx.translate(1,1);sim.drawSpocksPanel(ctx,spocksPose);
  }else if(m5Pose){
   ctx.imageSmoothingEnabled=false;sim.drawM5(ctx,m5Pose);
  }else if(clockPose){
   const state=sim.clockCreate(12,0,0);state.tops=[...clockPose.slice(0,6),0];state.lamps=clockPose.slice(6);
   ctx.imageSmoothingEnabled=false;sim.drawClock(ctx,state);
  }else if(brainPose){
   const [state,x,y,white]=brainPose;ctx.imageSmoothingEnabled=false;
   sim.drawBrainCell(ctx,{x,y,whiten:white,brainVariant:0},state);
  }else if(kirkPose){
   const [pose,eyesVisible,mouthVisible]=kirkPose;
   const [head,torso,arm]=data.actorData.kirk.poseComponents[pose-1];
   // Source overlays retain their last stable pose through turns10..14.
   // Direct turning-pose comparisons leave both overlays hidden.
   if(head>9&&(eyesVisible||mouthVisible))throw Error('Turning poses require hidden overlays');
   ctx.imageSmoothingEnabled=false;
   sim.firstMissionKirk(ctx,0,{head,torso,arm,overlayPose:head,eyesVisible,mouthVisible,
    background:kirkBackground,backgroundEffect:!!kirkBackground?.slots?.some(frame=>frame>=0)});
  }else if(tubePose){
   const [head,arm,sleeve]=tubePose;ctx.imageSmoothingEnabled=false;
   const state={head,arm,sleeve,electricalOn:!!tubeEffects?.[0],lightningOn:!!tubeEffects?.[1]};
   for(let i=0;i<(tubeEffects?.[2]||0);i++)sim.firstMissionTubePaletteSwap(state);
   sim.firstMissionTube(ctx,state);
  }else for(let frame=0;frame<Math.max(1,Math.round(SECONDS*30));frame++){
   while(action<actions.length && actions[action].at<=sim.t){sim.key({key:actions[action++].key,preventDefault(){}});}
   sim.step(1/30,ctx,WIDTH,HEIGHT);
  }
  document.title='trek-snapshot-ready';
 } catch(error) {document.title='trek-snapshot-error';document.body.append(String(error));}
})();</script>'''
    for key, value in {'WIDTH': width, 'HEIGHT': height, 'SEED': seed,
                       'SECONDS': seconds, 'SETTINGS': settings, 'ACTIONS': actions, 'BRAIN_POSE': brain_pose, 'KIRK_POSE': kirk_pose,'TUBE_POSE':tube_pose,'TUBE_EFFECTS':tube_effects,'CLOCK_POSE':clock_pose,'KIRK_BACKGROUND':kirk_background,'M5_POSE':m5_pose,'SPOCKS_POSE':spocks_pose,'ENGINEERING_POSE':engineering_pose,'FOOD_POSE':food_pose,'SPACE_SKY':space_sky,'ENTERPRISE33_POSE':enterprise33_pose,'COMMS_POSE':comms_pose,'SPACE_SHIPS_POSE':space_ships_pose,'SPACE_BACKGROUND':background_url}.items():
        script = script.replace(key, json.dumps(value).replace('<', '\\u003c').replace('&', '\\u0026'))

    class QuietHandler(SimpleHTTPRequestHandler):
        def log_message(self, *args):
            pass

    directory = ROOT / 'build'
    directory.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(prefix='trek-snapshot-', dir=directory) as scratch:
        scratch = Path(scratch)
        (scratch / 'snapshot.html').write_text(script)
        handler = partial(QuietHandler, directory=str(ROOT))
        server = ThreadingHTTPServer(('127.0.0.1', 0), handler)
        thread = Thread(target=server.serve_forever, daemon=True)
        thread.start()
        output = Path(output).resolve()
        output.parent.mkdir(parents=True, exist_ok=True)
        captured = scratch / 'frame.png'
        try:
            command = [
                chromium, '--headless', '--disable-gpu', '--hide-scrollbars',
                '--no-first-run', '--no-default-browser-check', '--mute-audio',
                '--user-data-dir=' + str(scratch / 'profile'),
                '--force-device-scale-factor=1', '--virtual-time-budget=10000',
                '--run-all-compositor-stages-before-draw', '--dump-dom',
                '--screenshot=' + str(captured),
                'http://127.0.0.1:' + str(server.server_port) + '/' +
                (scratch / 'snapshot.html').relative_to(ROOT).as_posix()
            ]
            outer_width, outer_height = width, height
            for attempt in range(3):
                result = subprocess.run(command + [f'--window-size={outer_width},{outer_height}'],
                                        capture_output=True, text=True, timeout=120)
                mismatch = re.search(r'Error: Unexpected viewport (\d+)x(\d+)', result.stdout)
                if not mismatch:
                    break
                # Headless Chromium still subtracts window chrome from CSS
                # height on some versions. Measure it, then capture a genuine
                # requested-size viewport instead of silently clipping content.
                actual_width, actual_height = map(int, mismatch.groups())
                outer_width += width - actual_width
                outer_height += height - actual_height
            if result.returncode or '<title>trek-snapshot-ready</title>' not in result.stdout:
                raise RuntimeError(result.stdout + '\n' + result.stderr)
            with Image.open(captured) as frame:
                if frame.width < width or frame.height < height:
                    raise RuntimeError('Chromium returned an incomplete frame')
                frame.crop((0, 0, width, height)).save(output)
        finally:
            server.shutdown()
            server.server_close()
    return output


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('module', help='Module slug, e.g. sickbay or tholian-web')
    parser.add_argument('output', type=Path)
    parser.add_argument('--seconds', type=float, default=15)
    parser.add_argument('--width', type=int, default=640)
    parser.add_argument('--height', type=int, default=360)
    parser.add_argument('--seed', type=int, default=1992)
    parser.add_argument('--option', action='append', default=[], metavar='NAME=VALUE')
    parser.add_argument('--actions', type=Path, help='JSON array of timed {at: seconds, key: name} inputs')
    parser.add_argument('--brain-pose', type=int, nargs=4, metavar=('STATE', 'X', 'Y', 'WHITE'),
                        help='Draw one original Brain Cells pose directly for native pixel comparisons')
    parser.add_argument('--kirk-pose', type=int, nargs=3, metavar=('POSE','EYES','MOUTH'),
                        help='Draw original Kirk pose1–21 with explicit eye/mouth overlay flags')
    parser.add_argument('--tube-pose',type=int,nargs=3,metavar=('HEAD','ARM','SLEEVE'),
                        help='Draw original Scotty tube component selectors without advancing the camera')
    parser.add_argument('--tube-effects',type=int,nargs=3,metavar=('LAMPS','SURFACES','PALETTE_CALLS'),
                        help='Freeze original electrical/palette state for source/native comparisons')
    parser.add_argument('--clock-pose',type=int,nargs=8,metavar=('T0','T1','T2','T3','T4','T5','L0','L1'),
                        help='Draw Chronometer with six original wheel tops and two lamp states1/2')
    parser.add_argument('--kirk-background',type=Path,help='Freeze recovered Kirk background state from JSON for native pixel comparison')
    parser.add_argument('--m5-pose',type=Path,help='Draw M-5 directly from JSON containing33 lights, flip:[X,Y] and blue flags')
    parser.add_argument('--spocks-pose',type=Path,help='Draw SpockScreen directly from JSON containing21 lamps and drawPhase0..3')
    parser.add_argument('--engineering-pose',type=Path,help='Draw Engineering directly from JSON containing104 cell colors and original strip bounds')
    parser.add_argument('--food-pose',type=Path,help='Draw Food Dispenser directly from JSON containing doors,food choices,lamps and button state')
    parser.add_argument('--space-sky',type=Path,help='Draw a recovered Space sky state directly for source/native pixel comparisons')
    parser.add_argument('--enterprise33-pose',type=Path,help='Draw original shared XEnterprise front/side phases and masks from JSON')
    parser.add_argument('--comms-pose',type=Path,help='Draw bounded original Communications glyph/actor state from JSON')
    parser.add_argument('--space-ships-pose',type=Path,help='Draw bounded original Space actor poses from JSON without advancing their controllers')
    parser.add_argument('--space-background',type=Path,help='Private PNG background for frozen Space raster comparisons')
    args = parser.parse_args()
    if not 0 <= args.seconds <= 600 or not 160 <= args.width <= 4096 or not 120 <= args.height <= 4096:
        parser.error('Time must be 0–600 seconds and dimensions 160–4096 by 120–4096')
    if any('=' not in option for option in args.option):
        parser.error('Options must use NAME=VALUE')
    print(snapshot(args.module, args.output, args.seconds, args.width, args.height,
                   args.seed, dict(option.split('=', 1) for option in args.option),
                   json.loads(args.actions.read_text()) if args.actions else None, args.brain_pose,args.kirk_pose,args.tube_pose,args.tube_effects,args.clock_pose,
                   json.loads(args.kirk_background.read_text()) if args.kirk_background else None,
                   json.loads(args.m5_pose.read_text()) if args.m5_pose else None,
                   json.loads(args.spocks_pose.read_text()) if args.spocks_pose else None,
                   json.loads(args.engineering_pose.read_text()) if args.engineering_pose else None,
                   json.loads(args.food_pose.read_text()) if args.food_pose else None,
                   json.loads(args.space_sky.read_text()) if args.space_sky else None,
                   json.loads(args.enterprise33_pose.read_text()) if args.enterprise33_pose else None,
                   json.loads(args.comms_pose.read_text()) if args.comms_pose else None,
                   json.loads(args.space_ships_pose.read_text()) if args.space_ships_pose else None,args.space_background))
