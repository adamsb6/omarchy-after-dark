"""Check original source banks and production XEnterprise painter pixels.

Pillow replays the production canvas requests without the browser. The expected
hashes come from executing original AD_MOD33 with original RGB/mask resources.
The optional snapshot helper separately qualifies Chromium canvas behavior.
"""
import hashlib
import json
from pathlib import Path
import subprocess
import unittest
from PIL import Image, ImageOps

ROOT = Path(__file__).resolve().parents[1]


def production_frames():
    script = r"""
    const fs=require('fs'),vm=require('vm'),data=JSON.parse(fs.readFileSync('all/art/startrek/space/index.json'));
    const fixture=JSON.parse(fs.readFileSync('tests/fixtures/enterprise33-source.json')),canvases=[];
    const document={createElement(){const c={id:'canvas'+canvases.length,width:0,height:0,ops:[]};canvases.push(c);
     let transform=[0,0,1,1],stack=[];const g={globalCompositeOperation:'source-over',
      save(){stack.push([...transform])},restore(){transform=stack.pop()},
      translate(x,y){transform[0]+=transform[2]*x;transform[1]+=transform[3]*y},scale(x,y){transform[2]*=x;transform[3]*=y},
      fillRect(...args){c.ops.push({kind:'fill',args,colour:this.fillStyle})},
      drawImage(image,...args){c.ops.push({kind:'draw',image:image.id,args,transform:[...transform],composite:this.globalCompositeOperation})}};
     c.getContext=()=>g;return c;}};
    const window={addEventListener(){},AfterDark:{define(){},setting(){return'space'}}};
    vm.runInNewContext(fs.readFileSync('all/modules/startrek.js','utf8'),{window,document,console});
    const sim=new window.AfterDarkStarTrek({});sim.data=data;sim.images=Object.fromEntries(Object.entries(data.bitmaps).map(([id,m])=>[id,{id,width:m.w,height:m.h}]));
    const frames=fixture.painter.views.map(v=>sim.enterprise33Frame(v.kind,v.phase,v.flip,v.masked).id);
    console.log(JSON.stringify({canvases,frames}));
    """
    plan = json.loads(subprocess.check_output(['node', '-e', script], cwd=ROOT, text=True))
    data = json.loads((ROOT/'all/art/startrek/space/index.json').read_text())
    sources = {key: Image.open(ROOT/'all/art/startrek/space'/record['file']).convert('RGBA') for key, record in data['bitmaps'].items()}
    records = {row['id']: row for row in plan['canvases']}
    def render(key):
        if key in sources: return sources[key]
        row = records[key]; out = Image.new('RGBA', (row['width'], row['height']))
        for op in row['ops']:
            a = op['args']
            if op['kind'] == 'fill':
                self_image = Image.new('RGBA', (a[2], a[3]), (0, 0, 0, 255)); out.paste(self_image, (a[0], a[1])); continue
            image = render(op['image'])
            if len(a) == 2: x, y = a; w, h = image.size
            elif len(a) == 8:
                sx, sy, sw, sh, x, y, w, h = a; image = image.crop((sx, sy, sx+sw, sy+sh)).resize((w, h), Image.Resampling.NEAREST)
            else: raise ValueError(('Unsupported production draw', op))
            tx, ty, scale_x, scale_y = op['transform']; x = tx+scale_x*x-(w if scale_x < 0 else 0); y = ty+scale_y*y-(h if scale_y < 0 else 0)
            if scale_x < 0: image = ImageOps.mirror(image)
            if scale_y < 0: image = ImageOps.flip(image)
            if op['composite'] == 'destination-in':
                if (x, y) != (0, 0) or image.size != out.size: raise ValueError('Unqualified mask geometry')
                out.putalpha(image.getchannel('A'))
            else: out.alpha_composite(image, (x, y))
        sources[key] = out; return out
    return [render(key) for key in plan['frames']]


class Enterprise33Tests(unittest.TestCase):
    def test_raw_banks_preserve_every_original_rgb_pixel(self):
        for slug in ['space', 'tholian-web']:
            data = json.loads((ROOT/'all/art/startrek'/slug/'index.json').read_text())
            for rid, row in data['enterprise33Source']['images'].items():
                image = Image.open(ROOT/'all/art/startrek'/slug/data['bitmaps'][row['bitmap']]['file']).convert('RGBA')
                self.assertEqual(image.getchannel('A').getextrema(), (255, 255), slug+'/'+rid)
                self.assertEqual(hashlib.sha256(image.convert('RGB').tobytes()).hexdigest(), row['rgbSha256'], slug+'/'+rid)
            for rid, row in data['enterprise33Source']['masks'].items():
                alpha = Image.open(ROOT/'all/art/startrek'/slug/data['bitmaps'][row['bitmap']]['file']).getchannel('A')
                self.assertEqual(list(alpha.size), row['canvasSize'])
                self.assertEqual(hashlib.sha256(alpha.tobytes()).hexdigest(), row['alphaSha256'])
                generic = Image.open(ROOT/'all/art/startrek'/slug/(rid+'.png')).getchannel('A')
                self.assertEqual(sum(a != b for a, b in zip(alpha.tobytes(), generic.tobytes())), 76 if rid == '1811' else 0)

    def test_production_painter_matches_24_original_rgb_and_mask_frames(self):
        fixture = json.loads((ROOT/'tests/fixtures/enterprise33-source.json').read_text())
        frames = production_frames(); self.assertEqual(len(frames), 24)
        for image, view in zip(frames, fixture['painter']['views']):
            self.assertEqual(list(image.size), view['size'])
            self.assertEqual(hashlib.sha256(image.tobytes()).hexdigest(), view['rgbaSha256'], str(view))


if __name__ == '__main__': unittest.main()
