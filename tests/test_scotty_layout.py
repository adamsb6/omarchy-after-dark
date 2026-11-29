"""Original Windows schematic programs, typography and asset identity."""
import copy
import importlib.util
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from PIL import Image

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'tools'))
from adscotty import TABLES, validate_contract


class ScottyLayoutTests(unittest.TestCase):
    def setUp(self):
        self.data=json.loads(TABLES.read_text())
        self.art=ROOT/'all/art/startrek/scottys-files'
        self.manifest=json.loads((self.art/'index.json').read_text())

    def test_all_fourteen_original_weighted_cards_and_views(self):
        cards=self.data['cards']
        self.assertEqual([card['constructorSegment'] for card in cards],
                         [4,12,17,14,15,16,5,20,20,20,13,13,18,19])
        parts=lambda i:[part['bitmap'] for node in cards[i]['nodes'] for part in node.get('parts',[])]
        self.assertEqual(parts(6),list(range(2200,2206)))
        self.assertEqual(parts(7),[2933,2934,2935])
        self.assertEqual(parts(8),[2936,2937,2938])
        self.assertEqual(parts(9),[2930,2931,2932])
        self.assertEqual(parts(10),[2940,2941,2942])
        self.assertEqual(parts(11),[2946,2947,2948])
        self.assertEqual(sum(len(node.get('parts',[])) for card in cards for node in card['nodes']),61)

    def test_native_medical_heading_and_per_line_fonts(self):
        title=self.data['cards'][4]['nodes'][0]
        self.assertEqual(title['xy'],[38,65])
        self.assertEqual(title['size'],[353,33])
        self.assertEqual(title['lineFonts'],['102','101'])
        self.assertEqual([(line['text'],line['xy'],line['font'],line['colour']) for line in title['lines']],
            [('MEDICAL SCANNER',[0,17],'102',[255,255,0]),
             ('STARFLEET COLLEGE OF MEDICINE STANDARD',[0,28],'101',[255,255,0])])
        font=self.manifest['fonts']['102'];x=0;pixels=0
        with Image.open(self.art/'font102.png') as atlas:
            for char in 'MEDICA':
                i=ord(char)-33;a,b=font['offsets'][i:i+2]
                pixels+=sum(alpha>0 for alpha in atlas.crop((a,0,b,22)).getchannel('A').tobytes())
                x+=b-a
        self.assertEqual((x,pixels),(120,1218),'Native frame149 independently matches these1218 yellow pixels')

    def test_original_phaser_parts_and_callouts_replace_the_vector_trace(self):
        front,side=self.data['cards'][6]['nodes'][2:]
        self.assertEqual(front['xy'],[399,147]);self.assertEqual(side['xy'],[204,323])
        self.assertEqual(front['parts'][0],dict(bitmap=2200,rect=[4,6,137,82]))
        self.assertEqual(side['parts'][0],dict(bitmap=2203,rect=[-16,7,256,82]))
        plate=next(row for row in front['annotations'] if row.get('text')=='FACE PLATE')
        self.assertEqual((plate['xy'],plate['font'],plate['colour']),([-24,-15],'100',[255,0,0]))
        self.assertTrue(any(row.get('kind')=='line' for row in side['annotations']))

    def test_import_contract_rejects_changed_metrics_and_art_bounds(self):
        self.assertEqual(validate_contract(self.manifest),self.manifest['scottySource'])
        for category,key,property in [('fonts','100','space'),('bitmaps','2200','w')]:
            changed=copy.deepcopy(self.manifest);changed[category][key][property]+=1
            with self.assertRaisesRegex(ValueError,'contract changed'):
                validate_contract(changed)

    @unittest.skipUnless(os.environ.get('AD_STAR_TREK_SOURCE') and importlib.util.find_spec('unicorn'),
                         'Original layout probe needs supplied originals and optional research Unicorn')
    def test_bounded_original_layout_probe_reproduces_every_program(self):
        with tempfile.TemporaryDirectory() as tmp:
            out=Path(tmp)/'layouts.json'
            subprocess.run([sys.executable,str(ROOT/'tools/trace_scotty_layout.py'),
                os.environ['AD_STAR_TREK_SOURCE'],'--output',str(out)],check=True,timeout=30,capture_output=True)
            self.assertEqual(json.loads(out.read_text()),self.data)


if __name__=='__main__':unittest.main()
