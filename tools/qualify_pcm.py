#!/usr/bin/env python3
"""Compare a known PCM sample with a silent-to-host VM WAV capture.

Research-only dependencies: NumPy and SciPy. This reads files; it never plays
audio or contacts a VM. A bounded sample-clock fit distinguishes accumulated
phase drift from corruption. It does not qualify audiovisual synchronization,
module cue selection, or a compressed decoder.
"""
import argparse
import hashlib
import json
from pathlib import Path

import numpy as np
from scipy import signal
from scipy.io import wavfile


def read_pcm(path, rate):
    original_rate, samples = wavfile.read(path)
    metadata = dict(sampleRate=int(original_rate), samples=len(samples),
                    channels=1 if samples.ndim == 1 else samples.shape[1],
                    sampleType=str(samples.dtype),
                    sha256=hashlib.sha256(Path(path).read_bytes()).hexdigest())
    if samples.dtype == np.uint8:
        samples = (samples.astype(float) - 128) / 128
    elif samples.dtype.kind == 'i':
        samples = samples.astype(float) / (2 ** (samples.dtype.itemsize * 8 - 1))
    elif samples.dtype.kind != 'f':
        raise ValueError('Unsupported PCM sample format')
    if samples.ndim > 1:
        metadata['maximumChannelDifference'] = float(np.max(np.ptp(samples, axis=1)))
        samples = samples.mean(axis=1)
    return signal.resample_poly(samples, rate, original_rate), metadata


def match(source, capture):
    """Pearson correlation with the entire source, never a favorable fragment."""
    if len(source) > len(capture):
        raise ValueError('Capture is shorter than the source at this rate')
    source = source - np.mean(source)
    energy = float(np.dot(source, source))
    if energy < 1e-14:
        raise ValueError('Source contains no measurable non-DC signal')
    n = len(source)
    sums = np.r_[0., np.cumsum(capture)]
    squares = np.r_[0., np.cumsum(capture * capture)]
    local_energy = np.maximum(squares[n:] - squares[:-n]
                              - (sums[n:] - sums[:-n]) ** 2 / n, 0.)
    correlations = signal.correlate(capture, source, mode='valid', method='fft')
    scores = correlations / np.sqrt(np.maximum(local_energy * energy, 1e-30))
    lag = int(np.argmax(scores))
    return float(scores[lag]), lag


def compare(source, capture, rate, max_clock_ppm=20000):
    source = np.asarray(source, dtype=float)
    capture = np.asarray(capture, dtype=float)
    if len(source) < 32 or not np.isfinite(source).all() or not np.isfinite(capture).all():
        raise ValueError('A finite source of at least 32 samples is required')
    # Require the complete known sample to fit. Padding is allowed only in the
    # capture, so silence or a brief matching fragment cannot inflate the score.
    unity = match(source, capture) if len(source) <= len(capture) else (None, None)
    bound = max_clock_ppm / 1e6
    lower = max(32, int(np.ceil(len(source) * (1 - bound))))
    upper = min(len(capture), int(np.floor(len(source) * (1 + bound))))
    if lower > upper:
        raise ValueError('Complete source does not fit within the allowed clock range')
    cache = {}

    def fit(length):
        length = int(length)
        if length not in cache:
            stretched = source if length == len(source) else signal.resample(source, length)
            cache[length] = match(stretched, capture)
        return cache[length][0]

    grid = np.unique(np.linspace(lower, upper, min(241, upper - lower + 1)).round().astype(int))
    candidates = sorted(grid, key=fit, reverse=True)[:3]
    spacing = int(np.ceil((upper - lower) / max(1, len(grid) - 1)))
    for candidate in candidates:
        for length in range(max(lower, candidate - spacing), min(upper, candidate + spacing) + 1):
            fit(length)
    length = max(cache, key=lambda n: cache[n][0])
    score, lag = cache[length]
    fitted = source if length == len(source) else signal.resample(source, length)
    fitted = fitted - fitted.mean()
    recorded = capture[lag:lag + length]
    recorded = recorded - recorded.mean()
    gain = float(np.dot(fitted, recorded) / np.dot(fitted, fitted))
    residual = recorded - fitted * gain
    snr = 10 * np.log10(max(float(np.dot(fitted * gain, fitted * gain)), 1e-30)
                        / max(float(np.dot(residual, residual)), 1e-30))
    ratio = length / len(source)
    return dict(analysisSampleRate=rate, sourceSamples=len(source), captureSamples=len(capture),
                searchBoundPpm=max_clock_ppm, unityRateCorrelation=unity[0],
                unityRateLagSamples=unity[1], clockCorrectedCorrelation=score,
                capturedDurationPerSourceDuration=ratio,
                inferredPlaybackRateMultiplier=1 / ratio,
                inferredPlaybackRateErrorPpm=(1 / ratio - 1) * 1e6,
                fittedGain=gain, fittedResidualSnrDb=float(snr),
                onsetSeconds=lag / rate,
                trailingSeconds=(len(capture) - lag - length) / rate,
                searchBoundaryReached=length in (lower, upper),
                scope='Complete-sample PCM identity after bounded constant-clock correction; '
                      'not module cue selection, compressed decoding, or audiovisual synchronization.')


def analyze(source_path, capture_path, rate=22050, max_clock_ppm=20000,
            capture_start=0., capture_seconds=None):
    source, source_metadata = read_pcm(source_path, rate)
    capture, capture_metadata = read_pcm(capture_path, rate)
    start = round(capture_start * rate)
    stop = len(capture) if capture_seconds is None else start + round(capture_seconds * rate)
    if start < 0 or stop <= start or start >= len(capture):
        raise ValueError('Capture window is empty or outside the recorded WAV')
    capture = capture[start:stop]
    result = compare(source, capture, rate, max_clock_ppm)
    result.update(source=source_metadata, capture=capture_metadata)
    result['captureWindowStartSeconds'] = start / rate
    result['audioStreamOnsetSeconds'] = start / rate + result['onsetSeconds']
    result['audioStreamOffsetsAreWallTimestamps'] = False
    # Classic SB DSP time constants use integer microsecond periods. Record
    # this prediction separately; never force the fit to agree with it.
    period = round(1e6 / source_metadata['sampleRate'])
    result['soundBlasterTimeConstantPrediction'] = dict(
        assumption='Device rate equals source rate; a mixer may resample before playback',
        periodMicroseconds=period, playbackRate=1e6 / period,
        capturedDurationPerSourceDuration=source_metadata['sampleRate'] * period / 1e6)
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('source', type=Path)
    parser.add_argument('capture', type=Path)
    parser.add_argument('--rate', type=int, default=22050)
    parser.add_argument('--max-clock-ppm', type=int, default=20000)
    parser.add_argument('--output', type=Path)
    parser.add_argument('--capture-start', type=float, default=0.)
    parser.add_argument('--capture-seconds', type=float)
    args = parser.parse_args()
    if args.rate < 1000 or not 0 <= args.max_clock_ppm <= 100000:
        parser.error('Use analysis rate >=1000 and clock bound0..100000ppm')
    result = analyze(args.source, args.capture, args.rate, args.max_clock_ppm,
                     args.capture_start, args.capture_seconds)
    encoded = json.dumps(result, indent=2) + '\n'
    if args.output:
        args.output.write_text(encoded)
    else:
        print(encoded, end='')


if __name__ == '__main__':
    main()
