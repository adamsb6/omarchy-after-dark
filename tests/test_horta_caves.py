"""Independent original-code qualification of Horta's cave geometry."""
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools'))


class HortaCaveTests(unittest.TestCase):
    @unittest.skipUnless(os.environ.get('AD_STAR_TREK_SOURCE') and importlib.util.find_spec('unicorn'),
                         'Original Horta research needs supplied source and Unicorn')
    def test_original_nested_chooser_and_redshirt_clearance(self):
        from generate_horta_chooser_fixtures import fixture
        expected = json.loads((ROOT / 'tests/fixtures/horta-original-chooser.json').read_text())
        self.assertEqual(fixture(Path(os.environ['AD_STAR_TREK_SOURCE'])), expected)

    @unittest.skipUnless(os.environ.get('AD_STAR_TREK_SOURCE') and importlib.util.find_spec('unicorn'),
                         'Original Horta research needs supplied source and Unicorn')
    def test_complete_original_opening_commands_and_paths(self):
        from horta_controller_oracle import build_oracle
        data = json.loads((ROOT / 'tests/fixtures/horta-original-openings.json').read_text())
        engines = {}
        for sample in data['samples']:
            viewport = sample['width'], sample['height']
            if viewport not in engines:
                engines[viewport] = build_oracle(Path(os.environ['AD_STAR_TREK_SOURCE']), *viewport)
            actual = engines[viewport](sample['seed'], sample['index'])
            self.assertEqual(actual['randomState'], sample['randomState'])
            for key in ('commands', 'path'):
                digest = hashlib.sha256(json.dumps(actual[key], separators=(',', ':')).encode()).hexdigest()
                self.assertEqual(digest, sample[key + 'Sha256'], str(sample))

    @unittest.skipUnless(os.environ.get('AD_STAR_TREK_SOURCE') and importlib.util.find_spec('unicorn'),
                         'Original Horta research needs supplied source and Unicorn')
    def test_original_candidates_collisions_and_progressive_strips(self):
        from horta_controller_oracle import build_oracle
        engine = build_oracle(Path(os.environ['AD_STAR_TREK_SOURCE']))
        fixtures = ROOT / 'tests/fixtures'
        for sample in json.loads((fixtures / 'horta-original-candidates.json').read_text()):
            result = engine.candidate(sample['seed'])
            digest = hashlib.sha256(json.dumps(result['path'], separators=(',', ':')).encode()).hexdigest()
            self.assertEqual(digest, sample['pathSha256'])
            self.assertEqual(result['randomState'], sample['randomState'])
        def line(spec):
            return [[spec['x'] + i, spec['y']] for i in range(spec['length'])]
        for sample in json.loads((fixtures / 'horta-original-collisions.json').read_text()):
            if 'seed' in sample:
                path, other = (engine.candidate(sample[key])['path'] for key in ('seed', 'otherSeed'))
            else:
                path, other = line(sample['horizontal']), line(sample['otherHorizontal'])
            self.assertEqual(engine.collision(path, [other], sample.get('openingRects', [])), sample['invalid'])
        for sample in json.loads((fixtures / 'horta-original-strips.json').read_text()):
            path = engine.candidate(sample['seed'])['path']
            self.assertEqual(engine.strips(path, sample['cursor'], sample['reverse']), sample['commands'])
        for sample in json.loads((fixtures / 'horta-original-transitions.json').read_text()):
            path = engine.candidate(sample['seed'])['path']
            actual = engine.transition(path, sample['phase'], sample['reverse'], sample['digging'])
            for step in actual:
                del step['image']
                del step['sprite']
            self.assertEqual(actual, sample['steps'])

    @unittest.skipUnless(os.environ.get('AD_STAR_TREK_SOURCE') and importlib.util.find_spec('unicorn'),
                         'Original Horta research needs supplied source and Unicorn')
    def test_original_fertility_hatching_and_raw_controls(self):
        from adextract import extract
        from adstartrek import horta_controller_data, horta_control_fields
        from horta_controller_oracle import build_oracle
        source = Path(os.environ['AD_STAR_TREK_SOURCE'])
        engine = build_oracle(source)
        fixtures = ROOT / 'tests/fixtures'
        eggs = json.loads((fixtures / 'horta-original-fertility.json').read_text())
        for sample in eggs['cases']:
            self.assertEqual(engine.fertility(eggs['path'], **sample['input']), sample['expected'])
        babies = json.loads((fixtures / 'horta-original-babies.json').read_text())
        for sample in babies['cases']:
            result = engine.baby(babies['path'], sample['seed'], sample['cursor'], sample['reverse'], sample['ticks'])
            self.assertEqual(result['initialDelay'], sample['initialDelay'])
            self.assertEqual(result['randomState'], sample['randomState'])
            digest = hashlib.sha256(json.dumps(result['states'], separators=(',', ':')).encode()).hexdigest()
            self.assertEqual(digest, sample['statesSha256'])
        _, resources = extract(source / 'HORTA.AD')
        manifest = json.loads((ROOT / 'all/art/startrek/horta/index.json').read_text())
        self.assertEqual(horta_controller_data(resources), manifest['hortaController'])
        fields = horta_control_fields(resources)
        self.assertEqual({field['name']: field['default'] for field in fields},
                         {key: value for key, value in manifest['defaults'].items() if key != 'sound'})


if __name__ == '__main__':
    unittest.main()
