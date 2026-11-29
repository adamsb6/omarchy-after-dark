"""Mission scheduler transcriptions compared with hash-qualified code fixtures."""
import json
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools'))
from mission_voice import MissionRandom, MissionPool, initial_timeline


class MissionVoiceTests(unittest.TestCase):
    def test_repeated_original_pool_draws_flags_weights_and_rng_state(self):
        source = json.loads((ROOT / 'tests/fixtures/mission-pool-source.json').read_text())
        for row in source['values']:
            with self.subTest(seed=row['seed'], slots=row['slots']):
                random = MissionRandom(row['seed'])
                pool = MissionPool(random, row['slots'], row['weights'])
                self.assertEqual(pool.values, row['initialValues'])
                self.assertEqual([pool.next() for _ in range(row['count'])], row['draws'])
                self.assertEqual((pool.values, pool.index, pool.history, random.seed),
                                 (row['finalValues'], row['index'], row['history'], row['seedAfter']))

    def test_original_closeup_voice_initialization_and_no_device_branch(self):
        source = json.loads((ROOT / 'tests/fixtures/mission-voice-source.json').read_text())
        lengths = {int(key): value for key, value in source['lengthsMilliseconds'].items()}
        for row in source['values']:
            with self.subTest(camera=row['camera'], seed=row['seed'], forced=row['forcedReturn'], device=row['soundDevice']):
                random = MissionRandom(row['seed'])
                description = source['pools'][row['camera']]
                pool = MissionPool(random, description['slots'], description['weights'])
                actual = initial_timeline(random, pool, source['slotCues'], lengths,
                                          row['forcedReturn'], row['soundDevice'])
                self.assertEqual(actual, {key: row[key] for key in actual})
                self.assertEqual(random.seed, row['seedAfter'])


if __name__ == '__main__':
    unittest.main()
