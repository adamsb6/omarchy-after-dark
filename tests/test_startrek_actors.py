"""Regressions for literal Mission/Spock composition and sound phrase tables."""
import importlib.util
import json
from pathlib import Path
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location('adstartrek_actors', ROOT/'tools/adstartrek_actors.py')
actors = importlib.util.module_from_spec(spec); spec.loader.exec_module(actors)


def manifest(slug):
    return json.loads((ROOT/'all/art/startrek'/slug/'index.json').read_text())


class ActorImportTests(unittest.TestCase):
    def test_mission_geometry_is_literal_center_relative(self):
        data = manifest('mission')['actorData']
        self.assertEqual(data['origin'], 'screen-center')
        self.assertEqual(data['polygonDepths'], [8,4,1])
        self.assertEqual([len(bank) for bank in data['polygons']], [12]*3)
        wall = data['polygons'][0][0]
        self.assertEqual(wall, dict(rgb=[63,63,63], points=[[-5000,-5000],[200,-5000],[200,-154],[-5000,-154]]))
        self.assertEqual([x['xy'] for x in data['bridgeDisplays']], [[-185,-231],[-9,-231]])
        self.assertEqual(data['enterpriseDisplay']['positions'][1], [221,-219])
        self.assertEqual(data['enterpriseDisplay']['frames'], [1,0])
        self.assertEqual(data['kirk']['legs'], dict(bitmap=3560,xy=[-55,30]))
        self.assertEqual(data['kirk']['torso']['positions'], [[-37,-85],[-42,-83]])

    def test_scotty_original_polygon_banks_and_component_maps(self):
        data=manifest('mission')['actorData']['tube']
        self.assertEqual(data['polygonDepths'],[4,8,1])
        self.assertEqual([len(bank) for bank in data['polygons']],[21]*3)
        self.assertEqual(data['polygons'][1][0]['points'],[[-56,40],[50,40],[138,134],[-116,134]])
        self.assertEqual(data['torso'],dict(bitmap=3330,xy=[-78,-56]))
        self.assertEqual(data['head']['frames'],[3,4,2,1,0])
        self.assertEqual(manifest('mission')['actorData']['bridgeSounds']['cues'],[1107,1108,1105,1106,1104,1102,1103,1110])

    def test_tube_sprite_colors_are_exact_original_palette_members(self):
        # This is why the original palette swap can change only its indexed
        #colors without requantizing or recoloring unrelated sprite pixels.
        from PIL import Image
        data=manifest('mission');palette={tuple(color) for color in data['actorData']['tube']['palette']['colors']}
        palette|={(0,0,0),(255,255,255)}
        colors=set()
        for rid in [3330,3340,3341,3350,3351,*range(3360,3365)]:
            with Image.open(ROOT/'all/art/startrek/mission'/data['bitmaps'][str(rid)]['file']) as image:
                pixels=image.convert('RGBA').tobytes()
            opaque={tuple(pixels[i:i+3]) for i in range(0,len(pixels),4) if pixels[i+3]}
            self.assertFalse(opaque-palette, 'Nonindexed color in originalTube sprite'+str(rid))
            colors|=opaque
        self.assertEqual(len(colors),66)
        self.assertIn((204,51,0),colors)

    def test_spock_slots_are_centers_with_signed_sentinels(self):
        data = manifest('spock')['actorData']
        self.assertEqual(data['origin'], 'head-center')
        self.assertEqual(data['mirroredBanks'], [1])
        self.assertEqual(data['pose']['groups'], [6,3,0,5,5,4,7])
        self.assertEqual(data['pose']['centers'], [[-1,77],[2,27],[0,0],[13,37],[-12,35],[-12,54],[8,23]])
        for table in [data['pose'],data['heads'],data['bending'],*data['sequences'].values()]:
            count=table['parts']*table['frames']
            self.assertEqual(len(table['groups']),count)
            self.assertEqual(len(table['images']),count)
            self.assertEqual(len(table['centers']),count)
            self.assertTrue(all(-2<=bank<len(data['banks']) for bank in table['groups']))
        self.assertIn(-2, data['sequences']['mind-meld']['groups'])
        self.assertIn([-100,-100], data['sequences']['mind-meld']['centers'])

    def test_lyre_phrase_rows_have_eight_words_not_ten(self):
        data=manifest('spock')['actorData']
        self.assertEqual(data['lyreSounds']['cues'],[1506,1507,1508])
        self.assertEqual(data['lyreSounds']['milliseconds'],[3010,1580,940])
        self.assertEqual(data['lyrePhrases'][0],[2,2,0,2,0,-1,0,0])
        self.assertEqual(data['lyrePhrases'][4],[2,0,0,1,2,0,1,-1])
        for row in data['lyrePhrases']:
            self.assertEqual(len(row),8)
            self.assertIn(-1,row)

    def test_phaser_and_drop_sequences_are_distinct(self):
        data=manifest('spock')['actorData']
        self.assertEqual(data['sequences']['phaser']['frames'],7)
        self.assertEqual(data['sequences']['drop-tricorder']['frames'],11)
        self.assertEqual(data['phaserAimRows'][0],[3,4,5,4,5,4,-1])
        self.assertEqual(data['sequenceSounds']['phaser']['cue'],1902)
        self.assertEqual(data['sequenceSounds']['dropTricorder']['cue'],1909)

    def test_rejects_unqualified_binary(self):
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/'SPOCK.AD';path.write_bytes(b'Not the qualified binary')
            with self.assertRaisesRegex(ValueError,'qualified only'):
                actors.spock_data(path)

    def test_original_source_reproduces_shipped_tables(self):
        source=Path('/tmp/after-dark-new-media/startrek-expanded')
        if not (source/'SPOCK.AD').exists():
            self.skipTest('Optional user-owned original media not staged')
        for binary,slug in [('MISSION.AD','mission'),('SPOCK.AD','spock')]:
            expected=manifest(slug)['actorData']
            if slug=='mission':
                # Bitmap export attaches lossless rendering-bank identifiers;
                #they are tested separately from the literal source tables.
                expected['kirk']['background'].pop('opaque')
                expected['kirk']['background']['tribbles'].pop('banks')
            self.assertEqual(actors.actor_data(source/binary),expected)


if __name__ == '__main__': unittest.main()
