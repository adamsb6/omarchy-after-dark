#!/usr/bin/env python3
"""Render a repeatable Star Trek reference frame with the production renderer.

Uses installed Chromium headlessly. No live desktop, settings, audio or lock
integration is used. Downloaded reference recordings stay outside the repository.
"""
import argparse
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


def snapshot(module, output, seconds=15, width=640, height=360, seed=1992, options=None, actions=None, brain_pose=None, kirk_pose=None, tube_pose=None,tube_effects=None,clock_pose=None):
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
    if clock_pose is not None and (module!='ship-panels' or len(clock_pose)!=8 or any(not isinstance(v,int) for v in clock_pose)
            or any(not low<=value<=80 for low,value in zip([-60,-4,-60,-4,-88,52],clock_pose[:6]))
            or any(value not in [1,2] for value in clock_pose[6:])
            or any(value is not None for value in [brain_pose,kirk_pose,tube_pose])):
        raise ValueError('Clock pose requires ship-panels, six wheel tops, and two lamp states1/2')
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
  const ctx=document.getElementById('frame').getContext('2d');
  const actions=ACTIONS,brainPose=BRAIN_POSE,kirkPose=KIRK_POSE,tubePose=TUBE_POSE,tubeEffects=TUBE_EFFECTS,clockPose=CLOCK_POSE;let action=0;
  if(clockPose){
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
   sim.firstMissionKirk(ctx,0,{head,torso,arm,overlayPose:head,eyesVisible,mouthVisible});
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
                       'SECONDS': seconds, 'SETTINGS': settings, 'ACTIONS': actions, 'BRAIN_POSE': brain_pose, 'KIRK_POSE': kirk_pose,'TUBE_POSE':tube_pose,'TUBE_EFFECTS':tube_effects,'CLOCK_POSE':clock_pose}.items():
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
    args = parser.parse_args()
    if not 0 <= args.seconds <= 600 or not 160 <= args.width <= 4096 or not 120 <= args.height <= 4096:
        parser.error('Time must be 0–600 seconds and dimensions 160–4096 by 120–4096')
    if any('=' not in option for option in args.option):
        parser.error('Options must use NAME=VALUE')
    print(snapshot(args.module, args.output, args.seconds, args.width, args.height,
                   args.seed, dict(option.split('=', 1) for option in args.option),
                   json.loads(args.actions.read_text()) if args.actions else None, args.brain_pose,args.kirk_pose,args.tube_pose,args.tube_effects,args.clock_pose))
