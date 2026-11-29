"""Research comparator regression; no audio output or guest access."""
import importlib.util
from pathlib import Path
import sys
import unittest

DEPENDENCIES = importlib.util.find_spec('numpy') and importlib.util.find_spec('scipy')
if DEPENDENCIES:
    import numpy as np
    from scipy import signal
    sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'tools'))
    from qualify_pcm import compare


@unittest.skipUnless(DEPENDENCIES, 'Research PCM analysis needs NumPy and SciPy')
class PcmQualificationTests(unittest.TestCase):
    def setUp(self):
        self.rate = 22050
        random = np.random.default_rng(47)
        self.source = signal.sosfilt(signal.butter(3, 3500, fs=self.rate, output='sos'),
                                     random.normal(size=6000))
        self.source *= np.hanning(len(self.source))

    def test_clock_drift_padding_and_gain_are_measured_separately(self):
        length = 5953
        recorded = signal.resample(self.source, length) * .65
        capture = np.r_[np.zeros(713), recorded, np.zeros(499)]
        result = compare(self.source, capture, self.rate)
        self.assertLess(result['unityRateCorrelation'], .4)
        self.assertGreater(result['clockCorrectedCorrelation'], .99999)
        self.assertAlmostEqual(result['capturedDurationPerSourceDuration'], length / 6000)
        self.assertAlmostEqual(result['onsetSeconds'], 713 / self.rate)
        self.assertAlmostEqual(result['trailingSeconds'], 499 / self.rate)
        self.assertAlmostEqual(result['fittedGain'], .65)
        self.assertFalse(result['searchBoundaryReached'])

    def test_unrelated_capture_does_not_qualify_from_a_short_fragment(self):
        capture = np.random.default_rng(9).normal(size=10000)
        capture[1000:1100] = self.source[1000:1100]
        result = compare(self.source, capture, self.rate)
        self.assertLess(result['clockCorrectedCorrelation'], .1)

    def test_constant_source_and_truncated_capture_are_rejected(self):
        with self.assertRaisesRegex(ValueError, 'non-DC'):
            compare(np.ones(100), np.ones(200), self.rate)
        with self.assertRaisesRegex(ValueError, 'does not fit'):
            compare(self.source, self.source[:3000], self.rate)


if __name__ == '__main__':
    unittest.main()
